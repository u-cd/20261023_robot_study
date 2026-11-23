"""画像方策を探索ノイズなしで6秒評価する。"""
import torch
from torch import nn
from image_task_reward import opposed_jaw_contact
from simulation_scene import jaw_tip_positions, BLOCK_HALF_SIZE


def evaluate(sim,scene,encoder,checkpoint,placement,reward_callback,dt):
    robot,block,camera=scene['robot'],scene['block'],scene['camera']
    device=robot.device;n=scene.num_envs
    actor=nn.Sequential(nn.Linear(517,128),nn.ELU(),nn.Linear(128,4)).to(device)
    saved=torch.load(checkpoint,map_location=device,weights_only=False)
    actor.load_state_dict(saved['actor']);actor.eval()
    ids=[robot.joint_names.index(k) for k in ('base','shoulder','elbow','wrist','left_jaw')]
    success=torch.zeros(n,device=device,dtype=torch.bool)
    grasped=success.clone();max_height=torch.zeros(n,device=device)
    min_distance=torch.full((n,),float('inf'),device=device)
    reward_sum=torch.zeros(n,device=device)
    jaw_ids=[robot.body_names.index(k) for k in ('JawShapeLeft','JawShapeRight')]
    mode=saved.get('control_mode','measured_increment')
    duration=saved.get('episode_limit_seconds',6)
    grip_open=saved.get('grip_open_deg',25)
    grip_closed=saved.get('grip_closed_deg',-8)
    command=robot.data.joint_pos.torch.clone()
    for step in range(round(duration/(dt*6))):
        sim.render();camera.update(dt)
        with torch.no_grad():
            rgb=camera.data.output['rgb'].torch[...,:3]
            obs=torch.cat((encoder(rgb),robot.data.joint_pos.torch[:,ids]),dim=1)
            action=actor(obs).clamp(-1,1)
        target=command.clone() if mode=='legacy' else robot.data.joint_pos.torch.clone()
        target[:,ids[3]]=torch.pi*70/180
        for a,j in enumerate((ids[0],ids[1],ids[2],ids[4])):
            target[:,j]+=action[:,a]*(torch.pi*3/180 if mode=='legacy' else .02)
        if mode=='legacy':
            target[:,ids[4]]=torch.pi/180*(grip_open-(action[:,3]+1)*.5*(grip_open-grip_closed))
        target[:,robot.joint_names.index('right_jaw')]=-target[:,ids[4]]
        target.clamp_(-torch.pi*85/180,torch.pi*85/180) if mode=='legacy' else target.clamp_(-1.4,1.4)
        command.copy_(target)
        for _ in range(6):
            robot.actuators.target_command.set_position_index(value=target)
            scene.write_data_to_sim();sim.step();robot.update(dt)
        block.update(dt)
        reward,done=reward_callback()
        reward_sum+=torch.where(success,0,reward);success|=done
        vectors=[scene[k].data.normal_force_matrix_w.torch.reshape(n,-1,3).sum(1) for k in ('left','right')]
        held,_=opposed_jaw_contact(*vectors);grasped|=held
        height=block.data.root_pos_w.torch[:,2]-scene.env_origins[:,2]-BLOCK_HALF_SIZE
        max_height=torch.maximum(max_height,height)
        midpoint=jaw_tip_positions(robot).mean(1)
        min_distance=torch.minimum(min_distance,(midpoint-block.data.root_pos_w.torch).norm(dim=-1))
    return dict(checkpoint=checkpoint,update=saved.get('update'),deterministic=True,
        num_envs=n,simulation_seconds=duration,control_mode=mode,successes=int(success.sum()),
        grasped_episodes=int(grasped.sum()),lifted_3cm_episodes=int((max_height>=.03).sum()),
        valid_release_episodes=int((placement.released & ~placement.disqualified).sum()),
        max_lift_m=max_height.tolist(),min_jaw_tip_midpoint_distance_m=min_distance.tolist(),
        note='Fixed initial placement; parallel trials are not independent randomized tests.')
