"""画像観測と物理ステップを通した最小PPO更新の疎通試験。タスク性能評価ではない。"""
import json
import time
from simulation_scene import BLOCK_HALF_SIZE
from pathlib import Path
import torch
from torch import nn
from torch.distributions import Normal
from image_task_reward import GRIP_OPEN_DEG, GRIP_FULL_CREDIT_DEG, GRIP_CLOSING_RANGE_DEG


def train_smoke(sim, robot, block, camera, encoder, dt, output, task_scene=False,reward_callback=None,
                iterations=2,resume=None,reset_reward=None,origins=None,max_seconds=None,
                control_mode='measured_increment',episode_seconds=6):
    torch.manual_seed(42)
    device = robot.device
    count=robot.data.joint_pos.torch.shape[0]
    episode_limit=max(1,round(episode_seconds/(dt*6)))
    if origins is None:
        origins=torch.zeros((count,3),device=device)
    ids = [robot.joint_names.index(n) for n in ('base','shoulder','elbow','wrist','left_jaw')]
    actor = nn.Sequential(nn.Linear(517,128),nn.ELU(),nn.Linear(128,4)).to(device)
    critic = nn.Sequential(nn.Linear(517,128),nn.ELU(),nn.Linear(128,1)).to(device)
    optimizer = torch.optim.Adam(list(actor.parameters())+list(critic.parameters()),lr=3e-4)
    start_update=0
    if resume:
        checkpoint=torch.load(resume,map_location=device,weights_only=False)
        actor.load_state_dict(checkpoint['actor']);critic.load_state_dict(checkpoint['critic'])
        optimizer.load_state_dict(checkpoint['optimizer'])
        start_update=checkpoint['update']
        torch.set_rng_state(checkpoint['torch_rng'].cpu())
        if 'cuda_rng' in checkpoint and torch.cuda.is_available():
            torch.cuda.set_rng_state_all([state.cpu() for state in checkpoint['cuda_rng']])
    if iterations<=start_update:
        raise ValueError('iterations must exceed checkpoint update')
    initial = torch.cat([p.detach().flatten() for p in actor.parameters()]).clone()
    def observe():
        sim.render()
        camera.update(dt)
        rgb = camera.data.output['rgb'].torch[...,:3]
        return torch.cat((encoder(rgb),robot.data.joint_pos.torch[:,ids]),dim=1).detach()
    records=[]
    def distance_to_block():
        from simulation_scene import jaw_tip_positions
        tips=jaw_tip_positions(robot)
        return (tips.mean(1)-block.data.root_pos_w.torch).norm(dim=-1)
    if task_scene:
        block.update(dt)
        initial_distance=distance_to_block().clamp_min(.01)
    total_steps=0
    episode_steps=torch.zeros(count,device=device,dtype=torch.long)
    episode_count=0;success_count=0
    output=Path(output)
    command_targets=robot.data.joint_pos.torch.clone()
    started=time.monotonic()
    completed_update=start_update
    def save_checkpoint(update):
        checkpoint=dict(actor=actor.state_dict(),critic=critic.state_dict(),
            optimizer=optimizer.state_dict(),update=update,torch_rng=torch.get_rng_state(),
            cuda_rng=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
            scope='image PPO; simulator starts a fresh episode on resume')
        checkpoint['control_mode']=control_mode
        checkpoint['episode_limit_seconds']=episode_seconds
        checkpoint['grip_open_deg']=GRIP_OPEN_DEG
        checkpoint['grip_closed_deg']=GRIP_FULL_CREDIT_DEG
        temporary=output.with_suffix('.pt.tmp')
        torch.save(checkpoint,temporary);temporary.replace(output.with_suffix('.pt'))
    for update in range(start_update,iterations):
        obs_list=[]; actions=[]; logs=[]; values=[]; rewards=[]; ends=[]; next_values=[]
        for step in range(32):
            obs=observe()
            with torch.no_grad():
                dist=Normal(actor(obs),.3)
                action=dist.sample()
                log=dist.log_prob(action).sum(-1)
                value=critic(obs).squeeze(-1)
            target=(command_targets.clone() if control_mode=='legacy' else robot.data.joint_pos.torch.clone())
            target[:,ids[3]]=torch.pi*70/180
            control=action.clamp(-1,1)*(torch.pi*3/180 if control_mode=='legacy' else .02)
            target[:,ids[0]]+=control[:,0]
            target[:,ids[1]]+=control[:,1]
            target[:,ids[2]]+=control[:,2]
            target[:,ids[4]]+=control[:,3]
            if control_mode=='legacy':
                # 元の方策と同じく、正の出力ほど閉じる。新CADでは左爪の角度減少が閉じ方向。
                target[:,ids[4]]=torch.pi/180*(GRIP_OPEN_DEG-(action[:,3].clamp(-1,1)+1)*.5*GRIP_CLOSING_RANGE_DEG)
            target[:,robot.joint_names.index('right_jaw')]=-target[:,ids[4]]
            target.clamp_(-torch.pi*85/180,torch.pi*85/180) if control_mode=='legacy' else target.clamp_(-1.4,1.4)
            command_targets.copy_(target)
            block.update(dt)
            before=(block.data.root_pos_w.torch[:,2]-origins[:,2]).clone()
            if task_scene:
                distance_before=distance_to_block()
            for _ in range(6):
                robot.actuators.target_command.set_position_index(value=target)
                robot.write_data_to_sim();sim.step();robot.update(dt)
            block.update(dt)
            reward=(block.data.root_pos_w.torch[:,2]-origins[:,2]-before)*100
            success=torch.zeros(count,device=device,dtype=torch.bool)
            if task_scene:
                # 接近は初期距離から合計1点。上下振動では利益を得ない差分報酬。
                approach=(distance_before-distance_to_block())/initial_distance
                old_height=(before-BLOCK_HALF_SIZE).clamp(0,.03)
                new_height=(block.data.root_pos_w.torch[:,2]-origins[:,2]-BLOCK_HALF_SIZE).clamp(0,.03)
                reward=approach+(new_height-old_height)/.03
                if reward_callback is not None:
                    placement_reward,success=reward_callback()
                    reward+=placement_reward
            total_steps+=1
            episode_steps+=1
            with torch.no_grad():
                next_value=critic(observe()).squeeze(-1)
            timeout=episode_steps>=episode_limit
            done=success | timeout
            ends.append(done.clone())
            next_values.append(next_value*~success)
            if task_scene and done.any():
                # 6秒の時間制限。物理状態を初期化して次の試行へ。
                env_ids=done.nonzero().flatten()
                pose=block.data.default_root_pose.torch[env_ids].clone()
                pose[:,:3]+=origins[env_ids]
                block.write_root_pose_to_sim_index(root_pose=pose,env_ids=env_ids)
                block.write_root_velocity_to_sim_index(root_velocity=torch.zeros((len(env_ids),6),device=device),env_ids=env_ids)
                reset_position=robot.data.default_joint_pos.torch[env_ids].clone()
                reset_position[:,ids[3]]=torch.pi*70/180
                robot.write_joint_position_to_sim_index(position=reset_position,env_ids=env_ids)
                robot.write_joint_velocity_to_sim_index(velocity=torch.zeros_like(reset_position),env_ids=env_ids)
                robot.actuators.target_command.set_position_index(value=reset_position,env_ids=env_ids)
                command_targets[env_ids]=reset_position
                robot.update(dt);block.update(dt)
                initial_distance[env_ids]=distance_to_block()[env_ids].clamp_min(.01)
                if reset_reward is not None:
                    reset_reward(env_ids) if count>1 else reset_reward()
                episode_steps[env_ids]=0;episode_count+=len(env_ids);success_count+=int(success.sum())
            obs_list.append(obs);actions.append(action);logs.append(log);values.append(value);rewards.append(reward)
        with torch.no_grad():
            returns=[];bootstrap=next_values[-1]
            for index in reversed(range(len(rewards))):
                bootstrap=torch.where(ends[index],next_values[index],bootstrap)
                bootstrap=rewards[index]+.99*bootstrap
                returns.insert(0,bootstrap)
        obs=torch.cat(obs_list);action=torch.cat(actions);old_log=torch.cat(logs)
        returns=torch.cat(returns).detach();adv=returns-torch.cat(values)
        adv=(adv-adv.mean())/(adv.std()+1e-8)
        for _ in range(3):
            dist=Normal(actor(obs),.3)
            ratio=(dist.log_prob(action).sum(-1)-old_log).exp()
            policy=-torch.minimum(ratio*adv,ratio.clamp(.8,1.2)*adv).mean()
            loss=policy+.5*(critic(obs).squeeze(-1)-returns).square().mean()-.005*dist.entropy().sum(-1).mean()
            assert torch.isfinite(loss)
            optimizer.zero_grad();loss.backward()
            nn.utils.clip_grad_norm_(list(actor.parameters())+list(critic.parameters()),1)
            optimizer.step()
        records.append(dict(update=update+1,loss=float(loss.detach()),reward_sum=float(torch.cat(rewards).sum())))
        completed_update=update+1
        print('PPO_SMOKE_UPDATE',records[-1],flush=True)
        if (update+1)%25==0 or update+1==iterations:
            save_checkpoint(update+1)
        if max_seconds is not None and time.monotonic()-started>=max_seconds:
            save_checkpoint(update+1)
            break
    delta=float((torch.cat([p.detach().flatten() for p in actor.parameters()])-initial).abs().max())
    assert delta>0
    report=dict(passed=True,scope='PPO integration smoke only; no task success claim',
                task_scene=task_scene, reward=('approach 1 + closing progress 1 + grasp held 0.1s once 1 + lift 1 + transport 1 + low release 3 + success 10'
                    if reward_callback else 'approach progress 1 + lift progress 1') if task_scene else 'height delta',
                updates=records,weight_change_max=delta,completed_updates=completed_update,
                wall_seconds=time.monotonic()-started,time_limit_seconds=max_seconds,
                control_mode=control_mode,
                resumed_from_update=start_update,episodes=episode_count,successes=success_count,
                episode_limit_seconds=episode_seconds,simulated_seconds=total_steps*dt*6,num_envs=count)
    output.write_text(json.dumps(report,indent=2))
    return report
