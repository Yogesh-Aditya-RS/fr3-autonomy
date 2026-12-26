"""Run one persistent, local FR3 simulation."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
from pathlib import Path


def generate_launch_description():
    script = Path(get_package_share_directory("fr3_sort")) / "scripts/session.py"
    defaults = {"seed": "43", "cube": "0", "gui": "1", "rviz": "1"}
    descriptions = {
        "seed": "Object positions, sizes, yaw and cylinder assignment",
        "cube": "Include a cube (0 or 1)",
        "gui": "Open the Gazebo client (0 or 1)",
        "rviz": "Open RViz (0 or 1)",
    }
    arguments = [DeclareLaunchArgument(name, default_value=value, description=descriptions[name])
                 for name, value in defaults.items()]
    return LaunchDescription(arguments + [
        ExecuteProcess(
            cmd=["python3", str(script), "start",
                 *[LaunchConfiguration(key) for key in defaults]],
            output="screen", on_exit=Shutdown(), sigterm_timeout="15", sigkill_timeout="10")
    ])
