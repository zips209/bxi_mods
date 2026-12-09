"""Registration only: no ROS nodes, network connections or motor commands at import."""
from bxi_example_py_elf3.framework.mod_api import ModDefinition, ResourceKey
from .core import load_config
from .gravity import ArmGravityModel
from .state import DeploymentState


def create_mod(context):
    cfg=load_config(context.mod_root / "deployment.yaml")
    key=ResourceKey("com.bxi.model_deployment/gravity")
    context.register_resource(key,lambda _:ArmGravityModel(),policy="startup")
    policy=context.resource(ResourceKey("com.bxi.basic_actions/without_arm_policy"))
    gravity=context.resource(key)
    return ModDefinition(state_factories={
        "deployment":lambda state:DeploymentState(state.name,state.state_id,policy,gravity,cfg)
    })
