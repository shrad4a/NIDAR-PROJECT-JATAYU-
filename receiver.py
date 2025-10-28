import serial
import time
import sys

print("=== 3DR Radio 915MHz - RECEIVER ===")
print("Listening for messages from 300m away...\n")

# Configure serial port for 3DR radio
PORT = 'COM11'  # Change this to your port
BAUD_RATE = 57600  # Default 3DR radio baud rate

try:
    # Open serial connection
    ser = serial.Serial(
        port=PORT,
        baudrate=BAUD_RATE,
        bytesize=serial.EIGHTBITS,
        parity=serial.PARITY_NONE,
        stopbits=serial.STOPBITS_ONE,
        timeout=1
    )
    
    print(f"Connected to 3DR Radio on {PORT} at {BAUD_RATE} baud")
    print("Waiting 2 seconds for radio initialization...")
    time.sleep(2)
    
    print("\n--- Listening for messages ---")
    print("Press Ctrl+C to exit\n")
    
    messages_received = 0
    last_message_time = time.time()
    
    while True:
        try:
            # Check if data is available
            if ser.in_waiting > 0:
                # Read incoming message
                message = ser.readline().decode('utf-8', errors='ignore').strip()
                
                if message:
                    messages_received += 1
                    current_time = time.strftime("%H:%M:%S")
                    
                    # Calculate time since last message
                    time_diff = time.time() - last_message_time
                    last_message_time = time.time()
                    
                    print(f"[{current_time}] ← RECEIVED: {message}")
                    print(f"   (Gap: {time_diff:.1f}s, Total: {messages_received})\n")
                    
                    # Send acknowledgment back
                    ack = f"ACK_{messages_received}\n"
                    ser.write(ack.encode('utf-8'))
            
            else:
                # No data, just wait a bit
                time.sleep(0.1)
        
        except Exception as e:
            print(f"✗ Error receiving message: {e}")
            time.sleep(1)
    
    ser.close()

except serial.SerialException as e:
    print(f"\n✗ Error opening serial port: {e}")
    print("\nTroubleshooting:")
    print("1. Check if 3DR radio is connected")
    print("2. Verify the COM port (check Device Manager on Windows)")
    print("3. Make sure no other program is using the port")
    print("4. Try different ports: COM3, COM4, COM5, etc.")
    sys.exit(1)

except KeyboardInterrupt:
    print(f"\n\nProgram stopped by user")
    print(f"Total messages received: {messages_received}")
    if 'ser' in locals() and ser.is_open:
        ser.close()
    sys.exit(0)