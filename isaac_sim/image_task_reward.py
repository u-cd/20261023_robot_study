"""画像PPO用の状態付き配置判定。入力は報酬専用でactorへ渡さない。"""
import torch
import math
from simulation_scene import BLOCK_HALF_SIZE, jaw_tip_positions


GRIP_OPEN_DEG = 25.0
GRIP_FULL_CREDIT_DEG = -12.0
GRIP_CLOSING_RANGE_DEG = GRIP_OPEN_DEG - GRIP_FULL_CREDIT_DEG


def distance_to_block(robot, block):
    """左右の爪先の中点からブロック中心までの距離を環境ごとに返す。"""
    tips = jaw_tip_positions(robot)
    return (tips.mean(1) - block.data.root_pos_w.torch).norm(dim=-1)


def block_height(block, origins):
    return block.data.root_pos_w.torch[:, 2] - origins[:, 2]


def approach_and_lift_reward(
    distance_before, distance_after, initial_distance, height_before, height_after
):
    approach = (distance_before - distance_after) / initial_distance
    # 高さの差分を使い、上下の繰り返しで点数が積み上がるのを防ぐ。
    old_height = (height_before - BLOCK_HALF_SIZE).clamp(0, .03)
    new_height = (height_after - BLOCK_HALF_SIZE).clamp(0, .03)
    return approach + (new_height - old_height) / .03


def between_jaw_tips(robot,block,radius=.0075):
    tips=jaw_tip_positions(robot)
    line=tips[:,1]-tips[:,0]
    fraction=((block.data.root_pos_w.torch-tips[:,0])*line).sum(-1)/line.square().sum(-1).clamp_min(1e-9)
    nearest=tips[:,0]+fraction[:,None]*line
    return (fraction>=0)&(fraction<=1)&((block.data.root_pos_w.torch-nearest).norm(dim=-1)<=radius)


def opposed_jaw_contact(left_force, right_force, threshold=.001):
    """左右接触に加えて、接触力が逆方向であることを要求する。N×3入力。"""
    left_norm=left_force.norm(dim=-1)
    right_norm=right_force.norm(dim=-1)
    cosine=(left_force*right_force).sum(-1)/(left_norm*right_norm).clamp_min(1e-9)
    held=(left_norm>threshold)&(right_norm>threshold)&(cosine<-.5)
    contact=(left_norm>threshold)|(right_norm>threshold)
    return held,contact


class PlacementReward:
    def __init__(self, count, device, dt=.05):
        self.dt = dt
        self.lifted = torch.zeros(count,device=device,dtype=torch.bool)
        self.released = torch.zeros_like(self.lifted)
        self.disqualified = torch.zeros_like(self.lifted)
        self.previous_held = torch.zeros_like(self.lifted)
        self.completed = torch.zeros_like(self.lifted)
        self.stable = torch.zeros(count,device=device)
        self.previous_distance = torch.zeros(count,device=device)
        self.transport_credit = torch.zeros(count,device=device)
        self.initial_distance = torch.ones(count,device=device)
        self.closing_credit=torch.zeros(count,device=device)
        self.previous_angle=torch.full((count,),float('nan'),device=device)
        self.previous_between=torch.zeros_like(self.lifted)
        self.grasp_duration=torch.zeros(count,device=device)
        self.grasp_awarded=torch.zeros_like(self.lifted)

    def reset(self, ids, distance):
        for state in (self.lifted,self.released,self.disqualified,self.previous_held,self.completed):
            state[ids]=False
        self.stable[ids]=0
        self.transport_credit[ids]=0
        self.closing_credit[ids]=0
        self.previous_angle[ids]=float('nan')
        self.previous_between[ids]=False
        self.grasp_duration[ids]=0
        self.grasp_awarded[ids]=False
        self.previous_distance[ids]=distance
        self.initial_distance[ids]=distance.clamp_min(.01)

    def step(self, *, distance, bottom_gap, height_above_start, held,
             jaw_contact, arm_contact, coin_contact, linear_speed, angular_speed,
             opening_angle=None,between=None):
        closing=torch.zeros_like(distance)
        if opening_angle is not None:
            eligible=(self.previous_between & between & torch.isfinite(self.previous_angle)
                      & ~self.released)
            raw=torch.nan_to_num((self.previous_angle-opening_angle)/math.radians(GRIP_CLOSING_RANGE_DEG))
            raw=torch.where(eligible,raw,torch.zeros_like(raw))
            closing=torch.maximum(-self.closing_credit,torch.minimum(raw,1-self.closing_credit))
            self.closing_credit+=closing
            self.previous_angle.copy_(opening_angle)
            self.previous_between.copy_(between)
        # heldは左右からの把持判定、接触は物理接触センサーから与える。
        self.grasp_duration=torch.where(held,self.grasp_duration+self.dt,
                                        torch.zeros_like(self.grasp_duration))
        grasp_event=(self.grasp_duration>=.1-1e-6)&~self.grasp_awarded
        self.grasp_awarded |= grasp_event
        self.lifted |= held & (height_above_start >= .03)
        raw=(self.previous_distance-distance)/self.initial_distance
        eligible=held & self.previous_held & self.lifted & ~self.released
        raw=torch.where(eligible,raw,torch.zeros_like(raw))
        credited=torch.maximum(-self.transport_credit,
                               torch.minimum(raw,1-self.transport_credit))
        self.transport_credit+=credited
        release_event=self.previous_held & ~jaw_contact & self.lifted & ~self.released
        valid_release=release_event & (distance<=.010) & (bottom_gap>=-.002) & (bottom_gap<=.002)
        self.disqualified |= release_event & ~valid_release
        self.released |= release_event
        self.disqualified |= self.released & arm_contact
        stable=(self.released & ~self.disqualified & coin_contact & ~jaw_contact
                & (distance<=.010) & (linear_speed<.01) & (angular_speed<.1))
        self.stable=torch.where(stable,self.stable+self.dt,torch.zeros_like(self.stable))
        success=(self.stable>=.5-1e-6) & ~self.completed
        reward=grasp_event.float()+closing+credited+valid_release.float()*3+success.float()*10
        self.completed |= success
        self.previous_held.copy_(held)
        self.previous_distance.copy_(distance)
        return reward,success
