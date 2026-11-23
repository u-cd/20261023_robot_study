"""シミュレーションの形状・配置・見た目・物理設定と幾何計算。

アーム本体は既存USDから読み込む。ほかのシーン定義はこのファイルに集約する。
Isaac Lab関連のimportはシミュレーター起動後のcreate_scene内で行う。

今後は、アーム・ブロック・コイン・床・照明・カメラなどのシーン全体を
USDへ保存し、Pythonから読み込む構成にしたい。現時点では未実施。
インスタンスを起動できず表示・動作を確認できないため、今はこの構成を保持する。
"""

BLOCK_SIZE = (.025, .025, .025)
BLOCK_HALF_SIZE = BLOCK_SIZE[2] / 2
BLOCK_POSITION = (.06, .005, .013)
COIN_RADIUS = .025
COIN_HEIGHT = .001
COIN_POSITION = (.04, .075, .0005)
CAMERA_EYE = (.25, 0, .20)
VIEW_EYE = (3, -3, 3)
VIEW_TARGET = (0, 0, 0)
CLOSED_GRIP_DEG = 24.0
CONTACT_CLEARANCE_MM = .2


def contact_boundary(z):
    """閉鎖姿勢の共通座標で歯と谷を定義。左右で同じ境界を共有する。"""
    phase = (z - 40) % 2
    return 0.7 * (1 - 2 * phase) if phase <= 1 else 0.7 * (2 * phase - 3)


def jaw_outline(side=1, pivot_half_mm=13.0, length_mm=48.0):
    """閉鎖時に接触面の角度と歯形が一致する輪郭。単位mm、未実測。"""
    from math import cos, sin, radians
    theta = radians(side * (CLOSED_GRIP_DEG - 16))
    scale = length_mm / 48.0
    outline = [(side*x*scale,y*scale) for x,y in [(-4,-2),(5,-2),(12,16),(12,32),(1,48)]]
    # 共通の鋸歯境界を各爪のローカルへ逆変換。片側は歯、反対側は谷。
    for z in range(48,39,-1):
        x = contact_boundary(z) * scale + side * CONTACT_CLEARANCE_MM / 2
        dx = x - side*pivot_half_mm
        outline.append((cos(theta)*dx + sin(theta)*z*scale,
                        -sin(theta)*dx + cos(theta)*z*scale))
    outline.extend([(side*5*scale,30*scale),(side*5*scale,18*scale)])
    return outline if side > 0 else outline[::-1]


def block_bottom_z(position, quaternion, half_size):
    from isaaclab.utils.math import quat_apply
    corners = position.new_tensor([[-1,-1,-1],[-1,-1,1],[-1,1,-1],[-1,1,1],
                                   [1,-1,-1],[1,-1,1],[1,1,-1],[1,1,1]]) * half_size
    corners = corners.expand(len(position), 8, 3)
    rotations = quaternion[:, None, :].expand(-1, 8, -1)
    rotated = quat_apply(rotations.reshape(-1, 4), corners.reshape(-1, 3)).reshape(-1, 8, 3)
    return position[:, 2] + rotated[:, :, 2].min(dim=1).values


def jaw_tip_positions(robot):
    from isaaclab.utils.math import quat_apply
    ids=[robot.body_names.index(n) for n in ('JawShapeLeft','JawShapeRight')]
    offsets=[]
    for side in (1,-1):
        polygon=jaw_outline(side,pivot_half_mm=10,length_mm=45)
        if side<0: polygon=polygon[::-1]
        teeth=polygon[5:14]
        offsets.append([sum(p[0] for p in teeth)/9*.001,sum(p[1] for p in teeth)/9*.001,.003])
    positions=robot.data.body_pos_w.torch[:,ids]
    count=positions.shape[0]
    tips=positions+quat_apply(robot.data.body_quat_w.torch[:,ids].reshape(-1,4),
        positions.new_tensor(offsets).expand(count,2,3).reshape(-1,3)).reshape(count,2,3)
    return tips


def apply_wood_floor(stage,texture):
    """床の衝突形状を維持して木目の表示メッシュを追加する。"""
    from pxr import Sdf, UsdGeom, UsdShade
    UsdGeom.Imageable(stage.GetPrimAtPath('/World/Floor')).MakeInvisible()
    mesh=UsdGeom.Mesh.Define(stage,'/World/WoodFloorVisual')
    mesh.CreatePointsAttr([(-5,-5,.0001),(5,-5,.0001),(5,5,.0001),(-5,5,.0001)])
    mesh.CreateFaceVertexCountsAttr([4]);mesh.CreateFaceVertexIndicesAttr([0,1,2,3])
    mesh.CreateSubdivisionSchemeAttr('none')
    uv=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,'vertex')
    uv.Set([(0,0),(20,0),(20,20),(0,20)])
    material=UsdShade.Material.Define(stage,'/World/WoodMaterial')
    surface=UsdShade.Shader.Define(stage,'/World/WoodMaterial/Surface')
    surface.CreateIdAttr('UsdPreviewSurface')
    surface.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.8)
    reader=UsdShade.Shader.Define(stage,'/World/WoodMaterial/UV')
    reader.CreateIdAttr('UsdPrimvarReader_float2')
    reader.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st')
    reader.CreateOutput('result',Sdf.ValueTypeNames.Float2)
    tex=UsdShade.Shader.Define(stage,'/World/WoodMaterial/Texture')
    tex.CreateIdAttr('UsdUVTexture')
    tex.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(texture)
    tex.CreateInput('sourceColorSpace',Sdf.ValueTypeNames.Token).Set('sRGB')
    for axis in ('S','T'):
        tex.CreateInput('wrap'+axis,Sdf.ValueTypeNames.Token).Set('repeat')
    tex.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(),'result')
    tex.CreateOutput('rgb',Sdf.ValueTypeNames.Float3)
    surface.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).ConnectToSource(tex.ConnectableAPI(),'rgb')
    material.CreateSurfaceOutput().ConnectToSource(surface.ConnectableAPI(),'surface')
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)


def create_scene(asset_path, num_envs, wood_texture=None):
    """USDの読込と全物体・センサーの生成。シミュレーター起動後に呼ぶ。"""
    import isaaclab.sim as sim_utils
    from isaaclab.assets import ArticulationCfg, AssetBaseCfg, RigidObjectCfg
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.scene import InteractiveScene, InteractiveSceneCfg
    from isaaclab.sensors import CameraCfg, ContactSensorCfg
    from isaaclab.utils import configclass
    from isaaclab_physx.renderers import IsaacRtxRendererCfg

    @configclass
    class SceneCfg(InteractiveSceneCfg):
        robot=ArticulationCfg(prim_path='{ENV_REGEX_NS}/Robot',
            spawn=sim_utils.UsdFileCfg(usd_path=asset_path,activate_contact_sensors=True,
                visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(.025,.025,.025),roughness=.8)),
            init_state=ArticulationCfg.InitialStateCfg(joint_pos={
                'base|shoulder|elbow':0,'wrist':1.2217304764,'left_jaw':.436332313,'right_jaw':-.436332313}),
            actuators={'joints':ImplicitActuatorCfg(joint_names_expr=['.*'],stiffness=None,damping=None,
                effort_limit_sim=.5,velocity_limit_sim=1.5)})
        block=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Block',
            spawn=sim_utils.CuboidCfg(size=BLOCK_SIZE,activate_contact_sensors=True,rigid_props=sim_utils.UsdPhysicsRigidBodyCfg(),
                collision_props=sim_utils.UsdPhysicsCollisionCfg(),mass_props=sim_utils.MassCfg(mass=.001),
                visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(.9,.9,.9))),
            init_state=RigidObjectCfg.InitialStateCfg(pos=BLOCK_POSITION))
        coin=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Coin',
            spawn=sim_utils.CylinderCfg(radius=COIN_RADIUS,height=COIN_HEIGHT,
                rigid_props=sim_utils.UsdPhysicsRigidBodyCfg(kinematic_enabled=True),
                collision_props=sim_utils.UsdPhysicsCollisionCfg(),
                visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(.025,.025,.025))),
            init_state=RigidObjectCfg.InitialStateCfg(pos=COIN_POSITION))
        camera=CameraCfg(prim_path='{ENV_REGEX_NS}/Camera',width=640,height=480,data_types=['rgb'],
            spawn=sim_utils.PinholeCameraCfg(focal_length=2.88,horizontal_aperture=4.608,
                vertical_aperture=3.456,clipping_range=(.01,2.5)),renderer_cfg=IsaacRtxRendererCfg())
        floor=AssetBaseCfg(prim_path='/World/Floor',spawn=sim_utils.GroundPlaneCfg(color=(.08,.10,.12)))
        light=AssetBaseCfg(prim_path='/World/Light',spawn=sim_utils.DomeLightCfg(intensity=500))
        left=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Robot/STEP_Export/JawShapeLeft',
            filter_prim_paths_expr=['{ENV_REGEX_NS}/Block'],update_period=0)
        right=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Robot/STEP_Export/JawShapeRight',
            filter_prim_paths_expr=['{ENV_REGEX_NS}/Block'],update_period=0)
        contacts=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Block',update_period=0,
            filter_prim_paths_expr=['{ENV_REGEX_NS}/Coin']+[
                '{ENV_REGEX_NS}/Robot/STEP_Export/'+name for name in (
                    'BasePlate','ShoulderSupport','UpperArm','Forearm','GripRotationBody','Palm','JawShapeLeft','JawShapeRight')])
    scene = InteractiveScene(SceneCfg(num_envs=num_envs, env_spacing=1, replicate_physics=True))
    if wood_texture:
        import omni.usd
        apply_wood_floor(omni.usd.get_context().get_stage(), wood_texture)
    return scene
