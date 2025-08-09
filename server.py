# async_cozmo_mcp_server.py

import asyncio
from io import BytesIO
import pycozmo
from mcp.server.fastmcp import FastMCP, Image
import threading
from concurrent.futures import ThreadPoolExecutor

# Create the MCP server
mcp = FastMCP("Cozmo Robot Control Server")

# Global Cozmo client instance
cozmo_client = None
executor = ThreadPoolExecutor(max_workers=4)

def initialize_cozmo():
    """Initialize connection to Cozmo robot (blocking operation)"""
    global cozmo_client
    try:
        cozmo_client = pycozmo.Client()
        cozmo_client.start()
        cozmo_client.connect()
        cozmo_client.wait_for_robot()
        # Enable camera and set basic parameters
        cozmo_client.enable_camera(enable=True, color=True)
        return "Cozmo connected successfully"
    except Exception as e:
        return f"Failed to connect to Cozmo: {str(e)}"

@mcp.tool()
async def connect_to_cozmo() -> str:
    """
    Establish connection to the Cozmo robot.
    :return: Connection status message
    """
    # Run blocking connection in thread pool to avoid blocking event loop
    return await asyncio.to_thread(initialize_cozmo)

@mcp.tool()
async def move_wheels(left_speed: float, right_speed: float, duration: float) -> str:
    """
    Control Cozmo's wheel motors directly.
    :param left_speed: Left wheel speed in mm/s (-220 to 220)
    :param right_speed: Right wheel speed in mm/s (-220 to 220)
    :param duration: Duration to drive in seconds
    :return: Status message
    """
    if not cozmo_client:
        return "Error: Not connected to Cozmo. Call connect_to_cozmo first."
    
    def _drive_wheels():
        try:
            cozmo_client.drive_wheels(
                lwheel_speed=left_speed,
                rwheel_speed=right_speed,
                duration=duration
            )
            return f"Moving wheels: left={left_speed}mm/s, right={right_speed}mm/s for {duration}s"
        except Exception as e:
            return f"Error moving wheels: {str(e)}"
    
    # Run blocking drive operation in thread pool
    return await asyncio.to_thread(_drive_wheels)

@mcp.tool()
async def move_forward(speed: float, duration: float) -> str:
    """
    Move Cozmo forward at specified speed for given duration.
    :param speed: Speed in mm/s (0 to 220)
    :param duration: Duration in seconds
    :return: Status message
    """
    return await move_wheels(speed, speed, duration)

@mcp.tool()
async def turn_in_place(speed: float, duration: float) -> str:
    """
    Turn Cozmo in place (positive speed = clockwise).
    :param speed: Turn speed in mm/s (-220 to 220)
    :param duration: Duration in seconds
    :return: Status message
    """
    return await move_wheels(speed, -speed, duration)

@mcp.tool()
async def set_head_angle(angle: float) -> str:
    """
    Set Cozmo's head angle.
    :param angle: Head angle in radians (-0.44 to 0.78 approximately)
    :return: Status message
    """
    if not cozmo_client:
        return "Error: Not connected to Cozmo. Call connect_to_cozmo first."
    
    def _set_head_angle():
        try:
            cozmo_client.set_head_angle(angle=angle)
            return f"Setting head angle to {angle} radians"
        except Exception as e:
            return f"Error setting head angle: {str(e)}"
    
    return await asyncio.to_thread(_set_head_angle)

@mcp.tool()
async def set_lift_height(height: float) -> str:
    """
    Set Cozmo's lift height.
    :param height: Lift height in mm (32.0 to 92.0)
    :return: Status message
    """
    if not cozmo_client:
        return "Error: Not connected to Cozmo. Call connect_to_cozmo first."
    
    def _set_lift_height():
        try:
            cozmo_client.set_lift_height(height=height)
            return f"Setting lift height to {height}mm"
        except Exception as e:
            return f"Error setting lift height: {str(e)}"
    
    return await asyncio.to_thread(_set_lift_height)

@mcp.tool()
def capture_image() -> Image:
    """
    Capture an image from Cozmo's camera. Note that the resolution is low and colors may be tinted.
    :return: Image from Cozmo's camera
    """
    if not cozmo_client:
        raise Exception("Not connected to Cozmo. Call connect_to_cozmo first.")

    image_event = threading.Event()
    image_container = {}

    cozmo_client.set_head_light(True)

    def on_camera_image(cli: pycozmo.Client, image):
        # Convert PIL image to raw bytes
        buffer = BytesIO()
        image.save(buffer, format='JPEG')
        image_bytes = buffer.getvalue()

        image_container['image_bytes'] = image_bytes
        image_event.set()

        cozmo_client.set_head_light(False)
        cli.del_handler(on_camera_image)

    cozmo_client.add_handler(pycozmo.event.EvtNewRawCameraImage, on_camera_image, one_shot=True)

    if not image_event.wait(timeout=2.0):
        raise Exception("Timeout waiting for camera image")

    return Image(data=image_container['image_bytes'], format="jpeg")

@mcp.tool()
async def read_sensors() -> dict:
    """
    Read current sensor values from Cozmo. This may include details about position, wheels, arm/head status, motion, power, and general information.
    :return: Dictionary containing sensor readings
    """
    if not cozmo_client:
        return {"error": "Not connected to Cozmo. Call connect_to_cozmo first."}
    
    imu_event = threading.Event()
    sensor_data_packet: dict

    def on_robot_state(cli: pycozmo.Client, pkt: pycozmo.protocol_encoder.RobotState):
        nonlocal sensor_data_packet
        sensor_data_packet = pkt
        imu_event.set()
        cli.del_handler(on_robot_state)

    cozmo_client.add_handler(pycozmo.protocol_encoder.RobotState, on_robot_state)
    
    if not imu_event.wait(timeout=2.0):
        raise Exception("Timeout waiting for sensor update")

    return sensor_data_packet

@mcp.tool()
async def stop_all_motors() -> str:
    """
    Stop all of Cozmo's motors immediately.
    :return: Status message
    """
    if not cozmo_client:
        return "Error: Not connected to Cozmo. Call connect_to_cozmo first."
    
    def _stop_motors():
        try:
            cozmo_client.stop_all_motors()
            return "All motors stopped"
        except Exception as e:
            return f"Error stopping motors: {str(e)}"
    
    return await asyncio.to_thread(_stop_motors)

# TODO this code is ai-generated and does not work properly! the Light class does not exist.
@mcp.tool()
async def set_backpack_lights(r: int, g: int, b: int) -> str:
    """
    Set Cozmo's backpack LED colors.
    :param r: Red intensity (0-31)
    :param g: Green intensity (0-31)
    :param b: Blue intensity (0-31)
    :return: Status message
    """
    if not cozmo_client:
        return "Error: Not connected to Cozmo. Call connect_to_cozmo first."
    
    def _set_lights():
        try:
            # Create light state for center LEDs (RGB)
            light_state = pycozmo.lights.Light(r, g, b)
            cozmo_client.set_backpack_lights_state(
                light1=light_state,
                light2=light_state,
                light3=light_state,
                light4=light_state,
                light5=light_state
            )
            return f"Set backpack lights to RGB({r}, {g}, {b})"
        except Exception as e:
            return f"Error setting backpack lights: {str(e)}"
    
    return await asyncio.to_thread(_set_lights)

@mcp.tool()
async def disconnect_cozmo() -> str:
    """
    Disconnect from Cozmo robot and clean up resources.
    :return: Disconnection status message
    """
    global cozmo_client
    
    def _disconnect():
        global cozmo_client
        if cozmo_client:
            try:
                cozmo_client.disconnect()
                cozmo_client.stop()
                cozmo_client = None
                return "Cozmo disconnected successfully"
            except Exception as e:
                return f"Error disconnecting: {str(e)}"
        return "Already disconnected from Cozmo"
    
    return await asyncio.to_thread(_disconnect)

@mcp.tool()
async def execute_movement_sequence(commands: list) -> str:
    """
    Execute a sequence of movement commands asynchronously.
    :param commands: List of movement commands like [{"action": "move_forward", "speed": 100, "duration": 2}, ...]
    :return: Status message
    """
    if not cozmo_client:
        return "Error: Not connected to Cozmo. Call connect_to_cozmo first."
    
    results = []
    
    for i, command in enumerate(commands):
        try:
            action = command.get("action")
            if action == "move_forward":
                result = await move_forward(command.get("speed", 100), command.get("duration", 1))
            elif action == "turn_in_place":
                result = await turn_in_place(command.get("speed", 100), command.get("duration", 1))
            elif action == "set_head_angle":
                result = await set_head_angle(command.get("angle", 0))
            elif action == "capture_image":
                result = await capture_image()
                # Only include success status for sequence, not full image data
                if isinstance(result, dict) and result.get("status") == "success":
                    result = f"Image captured at step {i+1}"
            elif action == "wait":
                await asyncio.sleep(command.get("duration", 1))
                result = f"Waited {command.get('duration', 1)} seconds"
            else:
                result = f"Unknown action: {action}"
            
            results.append(f"Step {i+1}: {result}")
            
        except Exception as e:
            results.append(f"Step {i+1}: Error - {str(e)}")
    
    return "Movement sequence completed:\n" + "\n".join(results)

# Add a cleanup function for graceful shutdown
async def cleanup():
    """Cleanup function to properly disconnect from Cozmo on shutdown"""
    global cozmo_client, executor
    if cozmo_client:
        try:
            await asyncio.to_thread(cozmo_client.disconnect)
            await asyncio.to_thread(cozmo_client.stop)
        except Exception:
            pass
    executor.shutdown(wait=True)

if __name__ == '__main__':
    try:
        # Run the MCP server
        mcp.run()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        asyncio.run(cleanup())
    finally:
        print("Server stopped.")