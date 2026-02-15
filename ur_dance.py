import rclpy
import math
from rclpy.action import ActionClient
from rclpy.node import Node
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint
from builtin_interfaces.msg import Duration

class UR5eAdvancedCommander(Node):
    def __init__(self):
        super().__init__('ur5e_advanced_dance')
        self._action_client = ActionClient(
            self, FollowJointTrajectory, '/joint_trajectory_controller/follow_joint_trajectory')

    def send_dance_goal(self):
        self.get_logger().info('等待底盘控制器就绪...')
        self._action_client.wait_for_server()

        goal_msg = FollowJointTrajectory.Goal()
        goal_msg.trajectory.joint_names = [
            'shoulder_pan_joint', 'shoulder_lift_joint', 'elbow_joint',
            'wrist_1_joint', 'wrist_2_joint', 'wrist_3_joint'
        ]

        self.get_logger().info('开始通过 for 循环计算连续波浪轨迹...')
        
        # 核心技巧：用 for 循环生成一条包含 20 个关键帧的连续动作
        for i in range(1, 21):
            point = JointTrajectoryPoint()
            
            # 利用 math.sin 产生平滑的来回震荡，1.5 和 0.8 用于放大幅度和调整频率
            pan = 1.5 * math.sin(i * 0.5)         # 关节1：底座左右大范围扫射 (-1.5 到 1.5 弧度)
            lift = -1.5 + 0.6 * math.cos(i * 0.5) # 关节2：大臂配合上下起伏
            elbow = 1.2 + 0.5 * math.sin(i * 0.5) # 关节3：小臂随之伸缩
            
            # 填入 6 个关节的实时角度
            point.positions = [pan, lift, elbow, -1.57, -1.57, 0.0]
            
            # 时间戳极为关键：告诉底层物理引擎，第 i 秒必须严格到达这个姿态
            # 这样 Gazebo 就会自动在关键帧之间做平滑的速度插值
            point.time_from_start = Duration(sec=i, nanosec=0)
            
            goal_msg.trajectory.points.append(point)

        self.get_logger().info('20 个连续动作帧规划完毕，开始下发！')
        self._action_client.send_goal_async(goal_msg)

def main(args=None):
    rclpy.init(args=args)
    action_client = UR5eAdvancedCommander()
    action_client.send_dance_goal()
    
    # 保持节点存活，直到整整 20 秒的动作全部跳完
    try:
        rclpy.spin(action_client)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()
