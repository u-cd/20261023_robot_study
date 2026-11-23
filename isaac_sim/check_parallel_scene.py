"""寸法修正版アームの並列シーンと画像観測を検証する。"""
import argparse
import json
from pathlib import Path
from simulation_scene import VIEW_EYE, VIEW_TARGET
from isaaclab.app import add_launcher_args, launch_simulation

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--asset',required=True)
p.add_argument('--output',required=True)
p.add_argument('--num-envs',type=int,default=16)
p.add_argument('--video',help='各環境のカメラ映像を一覧にしてMP4保存')
p.add_argument('--train-updates',type=int,default=0)
p.add_argument('--resume')
p.add_argument('--wood-texture')
p.add_argument('--max-seconds',type=float)
p.add_argument('--evaluate',help='学習せず、指定モデルを探索ノイズなしで評価')
p.add_argument('--control-mode',choices=['legacy','measured_increment'],default='legacy')
p.add_argument('--episode-seconds',type=float,default=12)
add_launcher_args(p)
args=p.parse_args();args.enable_cameras=True
import torch
import isaaclab.sim as sim_utils
from contextlib import ExitStack
cfg=sim_utils.SimulationCfg(device=args.device,dt=1/120)
if args.livestream>0:
    from isaaclab_visualizers.kit import KitVisualizerCfg
    cfg.visualizer_cfgs=[KitVisualizerCfg(eye=VIEW_EYE,lookat=VIEW_TARGET)]
application=ExitStack()
application.enter_context(launch_simulation(cfg,args))
from resnet_encoder import ResNetEncoder
from simulation_scene import (create_scene, block_bottom_z, BLOCK_HALF_SIZE,
                              COIN_POSITION, COIN_HEIGHT, CAMERA_EYE)

with application:
    sim=sim_utils.SimulationContext(cfg)
    scene=create_scene(args.asset,args.num_envs,args.wood_texture)
    sim.reset();scene.update(cfg.dt)
    if args.livestream>0:
        sim.set_camera_view(eye=VIEW_EYE,target=VIEW_TARGET)
    camera=scene['camera'];robot=scene['robot']
    origin=scene.env_origins
    camera.set_world_poses_from_view(origin+origin.new_tensor(CAMERA_EYE),origin)
    target=robot.data.default_joint_pos.torch.clone()
    for _ in range(240):
        robot.actuators.target_command.set_position_index(value=target)
        scene.write_data_to_sim();sim.step();scene.update(cfg.dt)
    for _ in range(4):
        sim.render();scene.update(cfg.dt)
    rgb=camera.data.output['rgb'].torch[...,:3]
    encoder=ResNetEncoder().to(args.device)
    features=encoder(rgb)
    assert features.shape==(args.num_envs,512),features.shape
    assert torch.isfinite(features).all()
    block_position=scene['block'].data.root_pos_w.torch-origin
    assert ((block_position[:,2]-BLOCK_HALF_SIZE).abs()<.002).all(),block_position
    from isaaclab.utils.math import quat_apply
    palm=robot.body_names.index('Palm')
    direction=quat_apply(robot.data.body_quat_w.torch[:,palm],origin.new_tensor([1,0,0]).expand(args.num_envs,3))
    tilt=torch.asin(direction[:,2].abs().clamp(0,1))*180/torch.pi
    assert tilt.max()<1,tilt
    report=dict(passed=True,num_envs=args.num_envs,rgb_shape=list(rgb.shape),
        features_shape=list(features.shape),opening_tilt_max_deg=float(tilt.max()),
        gpu_peak_allocated_mb=torch.cuda.max_memory_allocated()/1024**2)
    if args.train_updates or args.evaluate:
        from smoke_image_ppo import train_smoke
        from image_task_reward import PlacementReward,opposed_jaw_contact,between_jaw_tips
        placement=PlacementReward(args.num_envs,args.device,dt=cfg.dt*6)
        goal=origin[:,:2]+origin.new_tensor(COIN_POSITION[:2])
        block=scene['block']
        def reset_reward(env_ids):
            distance=(block.data.root_pos_w.torch[:,:2]-goal).norm(dim=-1)
            placement.reset(env_ids,distance[env_ids])
            for name in ('left','right','contacts'):
                scene[name].reset(env_ids)
        reset_reward(torch.arange(args.num_envs,device=args.device))
        def reward_callback():
            for name in ('left','right','contacts'):
                scene[name].update(cfg.dt*6)
            forces=[scene[name].data.normal_force_matrix_w.torch.reshape(args.num_envs,-1,3).sum(1)
                    for name in ('left','right')]
            held,contact=opposed_jaw_contact(*forces)
            matrix=scene['contacts'].data.normal_force_matrix_w.torch
            position=block.data.root_pos_w.torch
            bottom=block_bottom_z(position,block.data.root_quat_w.torch,BLOCK_HALF_SIZE)-origin[:,2]
            return placement.step(distance=(position[:,:2]-goal).norm(dim=-1),
                opening_angle=robot.data.joint_pos.torch[:,robot.joint_names.index('left_jaw')],
                between=between_jaw_tips(robot,block),
                bottom_gap=bottom-COIN_HEIGHT,height_above_start=position[:,2]-origin[:,2]-BLOCK_HALF_SIZE,
                held=held,jaw_contact=contact,arm_contact=(matrix[:,0,1:].norm(dim=-1)>.001).any(-1),
                coin_contact=matrix[:,0,0].norm(dim=-1)>.001,
                linear_speed=block.data.root_lin_vel_w.torch.norm(dim=-1),
                angular_speed=block.data.root_ang_vel_w.torch.norm(dim=-1))
        if args.evaluate:
            from evaluate_image_policy import evaluate
            result=evaluate(sim,scene,encoder,args.evaluate,placement,reward_callback,cfg.dt)
            Path(args.output).write_text(json.dumps(result,indent=2))
            print('POLICY_EVALUATED',result,flush=True)
            raise SystemExit(0)
        result=train_smoke(sim,robot,scene['block'],camera,encoder,cfg.dt,args.output,
            task_scene=True,iterations=args.train_updates,origins=origin,
            reward_callback=reward_callback,reset_reward=reset_reward,resume=args.resume,
            max_seconds=args.max_seconds,control_mode=args.control_mode,episode_seconds=args.episode_seconds)
        print('PARALLEL_PPO_PASSED',result,flush=True)
        raise SystemExit(0)
    if args.video:
        import imageio.v2 as imageio
        import math
        columns=math.ceil(math.sqrt(args.num_envs))
        rows=math.ceil(args.num_envs/columns)
        writer=imageio.get_writer(args.video,fps=10,codec='libx264',pixelformat='yuv420p')
        try:
            for frame in range(60):
                phase=2*math.pi*frame/60
                target[:,robot.joint_names.index('base')]=.15*math.sin(phase)
                target[:,robot.joint_names.index('shoulder')]=.10*math.sin(phase)
                target[:,robot.joint_names.index('elbow')]=-.10*math.sin(phase)
                for _ in range(12):
                    robot.actuators.target_command.set_position_index(value=target)
                    scene.write_data_to_sim();sim.step();scene.update(cfg.dt)
                images=camera.data.output['rgb'].torch[...,:3]
                small=images[:,::4,::4].contiguous()
                canvas=torch.zeros((rows*120,columns*160,3),dtype=torch.uint8,device=small.device)
                for index in range(args.num_envs):
                    y,x=divmod(index,columns)
                    canvas[y*120:(y+1)*120,x*160:(x+1)*160]=small[index]
                writer.append_data(canvas.cpu().numpy())
        finally:
            writer.close()
        report['video']=args.video
        report['video_scope']='scripted joint motion, not learned policy'
    Path(args.output).write_text(json.dumps(report,indent=2))
    print('PARALLEL_SCENE_PASSED',report,flush=True)
