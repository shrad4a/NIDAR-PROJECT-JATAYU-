import serial
import time
import sys

print("=== 3DR Radio 915MHz - SOURCE (Sender) ===")
print("Testing range: 300 meters\n")

# Configure serial port for 3DR radio
# Change COM port based on your system
# Windows: 'COM3', 'COM4', etc.
# Linux/Mac: '/dev/ttyUSB0', '/dev/ttyUSB1', etc.

PORT = 'COM16'  # Change this to your port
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
    
    print("\n--- Ready to send messages ---")
    print("Type your message and press Enter (or 'exit' to quit)\n")
    
    message_count = 0
    
    while True:
        # Get message from user
        message = input("Enter message: ")
        
        if message.lower() == 'exit':
            print("Exiting...")
            break
        
        if not message:
            continue
        
        # Add timestamp and message number
        message_count += 1
        timestamp = time.strftime("%H:%M:%S")
        full_message = f"[{message_count}][{timestamp}] {message}\n"
        
        try:
            # Send message
            ser.write(full_message.encode('utf-8'))
            print(f"✓ SENT: {full_message.strip()}")
            
            # Wait a bit to check for acknowledgment
            time.sleep(0.5)
            
            # Check if there's any response
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    print(f"← RECEIVED ACK: {response}")
            
        except Exception as e:
            print(f"✗ Error sending message: {e}")
    
    ser.close()
    print("Serial connection closed.")

except serial.SerialException as e:
    print(f"\n✗ Error opening serial port: {e}")
    print("\nTroubleshooting:")
    print("1. Check if 3DR radio is connected")
    print("2. Verify the COM port (check Device Manager on Windows)")
    print("3. Make sure no other program is using the port")
    print("4. Try different ports: COM3, COM4, COM5, etc.")
    print("\nOn Windows, run: mode")
    print("On Linux, run: ls /dev/ttyUSB*")
    sys.exit(1)

except KeyboardInterrupt:
    print("\n\nProgram interrupted by user")
    if 'ser' in locals() and ser.is_open:
        ser.close()
    sys.exit(0)