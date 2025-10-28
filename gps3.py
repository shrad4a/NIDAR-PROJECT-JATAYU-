#!/usr/bin/env python3
"""
mavsdk_pixhawk_monitor.py

MAVSDK-Python equivalent of the provided DroneKit code.
Connects to Pixhawk/Cube over serial, attempts to arm, and prints telemetry.
"""

import asyncio
import time
from mavsdk import System
from mavsdk import telemetry as tm  # type: ignore

# Configuration
CONNECTION_STR = "serial:///dev/ttyAMA0:57600"  # change if needed
ARM_TIMEOUT_S = 10
TELEMETRY_INTERVAL_S = 2.0

async def wait_for_connection(drone: System, timeout: float = 10.0):
    """Wait until the system is connected (discovered)"""
    print(f"🔌 Connecting to vehicle at {CONNECTION_STR}...")
    await drone.connect(system_address=CONNECTION_STR)

    start = time.time()
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("✅ MAVSDK: system discovered and connected")
            return True
        if time.time() - start > timeout:
            print("❌ Connection timed out waiting for system to be discovered")
            return False
    return False

async def get_one(generator, timeout=0.8):
    """
    Helper to fetch a single item from an async generator.
    Returns item or None on timeout/error.
    """
    try:
        return await asyncio.wait_for(generator.__anext__(), timeout=timeout)
    except Exception:
        return None
async def main():
    drone = System()

    try:
        ok = await wait_for_connection(drone, timeout=15.0)
        if not ok:
            return

        # Get basic system info once
        print("🔎 Gathering initial health info...")
        health = await get_one(drone.telemetry.health())
        if health:
            print(f"📋 Health summary: armable={health.is_armable} | "
                  f"global_pos_ok={health.is_global_position_ok} | home_ok={health.is_home_position_ok}")
        else:
            print("⚠ Couldn't read initial health (timed out)")

        # Show current flight mode if available
        flight_mode = await get_one(drone.telemetry.flight_mode())
        if flight_mode is not None:
            print(f"🧭 Flight mode: {flight_mode}")
        else:
            print("🧭 Flight mode: (no data yet)")

        # Attempt Arming (if armable)
        print("\n🔄 Preparing to arm the drone...")
        # Re-check health to decide armability
        health = await get_one(drone.telemetry.health())
        if health and health.is_armable:
            print("🟢 Vehicle is armable -> attempting to arm (via Action.arm())")
            try:
                await drone.action.arm()
            except Exception as e:
                print(f"❌ Action.arm() returned an error: {e}")

            # Wait for the vehicle to report armed state
            start = time.time()
            armed = False
            while time.time() - start < ARM_TIMEOUT_S:
                armed_state = await get_one(drone.telemetry.armed())
                if armed_state is not None:
                    if armed_state:
                        armed = True
                        break
                print("⏳ Waiting for arming...")
                await asyncio.sleep(1)

            if armed:
                print("✅ ARMED SUCCESSFULLY!")
            else:
                print("❌ ARMING FAILED or TIMED OUT. Check safety switch, pre-arm checks, or set GUIDED mode in GCS.")
        else:
            print("❌ Vehicle is not armable right now. Check GPS lock, sensor calibrations and safety switch.")
            if health:
                print(f"   (health flags) armable={health.is_armable}, global_ok={health.is_global_position_ok}, home_ok={health.is_home_position_ok}")

        print("\n📊 Starting telemetry loop. Press Ctrl+C to stop.\n")

        # Continuous telemetry loop
        while True:
            try:
                # connection/heartbeat-like info
                conn_state = await get_one(drone.core.connection_state())
                connected = conn_state.is_connected if conn_state is not None else False

                # armed
                armed_val = await get_one(drone.telemetry.armed())
                armed_str = "Yes" if armed_val else "No" if armed_val is not None else "Unknown"

                # GPS info
                gps = await get_one(drone.telemetry.gps_info())
                if gps is not None:
                    fix_map = {
                         0: "No GPS",
                        1: "No Fix",
                        2: "2D Fix",
                        3: "3D Fix",
                        4: "DGPS",
                        5: "RTK Float",
                        6: "RTK Fixed"
                    }
                    fix_type = fix_map.get(gps.fix_type, f"Fix{gps.fix_type}")
                    gps_str = f"{fix_type} | Sats: {gps.num_satellites}"
                else:
                    gps_str = "No GPS data"

                # Position (global)
                pos = await get_one(drone.telemetry.position())
                if pos is not None and not (pos.latitude_deg != pos.latitude_deg):  # avoid NaN
                    pos_str = f"Lat: {pos.latitude_deg:.7f} | Lon: {pos.longitude_deg:.7f} | Alt(AMSL): {pos.absolute_altitude_m:.1f}m"
                else:
                    pos_str = "No position"

                # Attitude (euler)
                att = await get_one(drone.telemetry.attitude_euler())
                if att is not None:
                    att_str = f"Roll: {att.roll_deg:.1f}° | Pitch: {att.pitch_deg:.1f}° | Yaw: {att.yaw_deg:.1f}°"
                else:
                    att_str = "No attitude"

                # Flight mode
                fm = await get_one(drone.telemetry.flight_mode())
                fm_str = fm if fm is not None else "Unknown"

                # Print status block
                print(f"🔌 Connected: {connected} | 🧭 Mode: {fm_str} | 🚨 Armed: {armed_str}")
                print(f"🛰  GPS: {gps_str}")
                print(f"📍 {pos_str}")
                print(f"🔁 {att_str}")
                print("-" * 80)
                await asyncio.sleep(TELEMETRY_INTERVAL_S)

            except KeyboardInterrupt:
                print("\n👋 Keyboard interrupt, exiting telemetry loop...")
                break

            except Exception as e:
                print(f"❌ Telemetry read error: {e}")
                await asyncio.sleep(1)

    except Exception as e:
        print(f"❌ Main error: {e}")

    finally:
        # try disarm or just disconnect politely
        try:
            # do not force disarm here; just print status and exit
            print("🔌 Closing connection (exiting)...")
            # There is no explicit close() for System; deleting/ending program suffices.
        except Exception:
            pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Script interrupted by user")