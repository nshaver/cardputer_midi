import os, sys, io
import M5
from M5 import *
from machine import UART
from hardware import MatrixKeyboard
import time
time.sleep_ms(20)
uart = UART(2, baudrate=31250, tx=2, rx=1) # Adjust pins as per your M5Stack device and MIDI Unit connection
KeyPressed = None
KeyCodeDisp = None
kb = None
KeyCode = None
last_note_time = 0
heartbeat_ms=0
display_mode = "waiting"
def show_waiting_screen():
    """Displays the waiting message on the screen."""
    M5.Display.fillScreen(0x000000)
    M5.Display.setCursor(10, 10)
    M5.Display.print("Waiting...")
def show_note_on_screen(note_name, velocity):
    """Displays a received Note On message."""
    M5.Display.fillScreen(0x000000)
    M5.Display.setCursor(10, 10)
    M5.Display.print(f"Note On: {note_name}")
    M5.Display.setCursor(10, 30)
    M5.Display.print(f"Velocity: {velocity}")
def show_note_off_screen(note_name):
    """Displays a received Note Off message."""
    M5.Display.fillScreen(0x000000)
    M5.Display.setCursor(10, 10)
    M5.Display.print(f"Note Off: {note_name}")
def send_midi_note_on(note, velocity):
    uart.write(bytes([0x90, note, velocity])) # Note On message (Channel 1)
def send_midi_note_off(note, velocity):
    uart.write(bytes([0x80, note, velocity])) # Note Off message (Channel 1)

def send_all_notes_off():
    for channel in range(16):
        status_byte = 0xB0 | channel
        message = bytes([status_byte, 0x7B, 0x00])
        uart.write(message)
        time.sleep_ms(5)
    print("Sent All Notes Off message to all channels.")
    M5.Display.setCursor(10, 70)
    M5.Display.print("All Notes Off")
def get_note_name(note_number):
    notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    octave = (note_number // 12) - 1
    note_name = notes[note_number % 12]
    return f"{note_name}{octave}"
def setup():
  global KeyPressed, KeyCodeDisp, kb, KeyCode
  M5.begin()
  M5.Display.setTextSize(2)
  M5.Display.setTextColor(0xFFFFFF) # White text
  kb = MatrixKeyboard()
  kb.set_callback(kb_pressed_event)
  show_waiting_screen()
  last_note_time = time.ticks_ms()
  send_all_notes_off()
  heartbeat_ms=time.ticks_ms()+1000

def kb_pressed_event(kb_0):
  global KeyPressed, KeyCodeDisp, kb, KeyCode
  KeyCode = kb.get_key()
  M5.Display.fillScreen(0x000000)
  M5.Display.setCursor(10, 50)
  M5.Display.print(f"Key: {KeyCode}")
  if KeyCode==96:
    send_all_notes_off()
# --- Define Cleanup Function ---
def cleanup():
    """Runs when Ctrl+C is pressed to ensure a clean serial exit."""
    # Place any critical shutdown code here
    print("\n[INFO] Program interrupted. Running cleanup...")
    
    # 1. Close files or network connections
    # if my_file:
    #     my_file.close()

    # 2. Reset hardware to a safe state (e.g., turn off LEDs/motors)
    # led.value(0) 

    # A final short delay can help clear the buffer before MicroPython exits
    time.sleep(0.3) 
    print("[INFO] Cleanup complete. Exiting...")
    # -------------------------------

def loop():
    try:
        global KeyPressed, KeyCodeDisp, kb, KeyCode, last_note_time, display_mode,heartbeat_ms
        while True:
            if time.ticks_ms()>=heartbeat_ms:
                heartbeat_ms=time.ticks_ms()+2000
                print ("heartbeat...")
            M5.update()
            kb.tick()
            # Read from UART and process MIDI messages
            if uart.any():
                status_byte = uart.read(1)
                if status_byte is None:
                    continue

                status = int.from_bytes(status_byte, 'big')

                if status==248 or status==254:
                  # do nothing
                  status=status
                else:
                  print(f"Status: {status}")

                if (status & 0xF0) == 0x90: # Note On
                    if uart.any() >= 2:
                        note_byte = uart.read(1)
                        velocity_byte = uart.read(1)
                        
                        if note_byte and velocity_byte:
                            note = int.from_bytes(note_byte, 'big')
                            velocity = int.from_bytes(velocity_byte, 'big')
                            
                            if velocity > 0:
                                note_name = get_note_name(note)
                                show_note_on_screen(note_name, velocity)
                                display_mode = "note"
                            else: # Note Off (velocity 0)
                                note_name = get_note_name(note)
                                show_note_off_screen(note_name)
                                last_note_time = time.ticks_ms()
                                display_mode = "noteoff"

                elif (status & 0xF0) == 0x80: # Note Off
                    if uart.any() >= 2:
                        note_byte = uart.read(1)
                        uart.read(1) # Read and discard velocity
                        
                        if note_byte:
                            note = int.from_bytes(note_byte, 'big')
                            note_name = get_note_name(note)
                            show_note_off_screen(note_name)
                            last_note_time = time.ticks_ms()
                            display_mode = "noteoff"
            
            # Check for timeout and return to waiting screen
            if display_mode == "noteoff" and (time.ticks_ms() - last_note_time) > 2000:
                # show_waiting_screen()
                display_mode = "waiting"
                
            time.sleep(0.01)
    except KeyboardInterrupt:
        # This block executes ONLY when Ctrl+C is pressed
        cleanup()

if __name__ == '__main__':
  try:
    setup()
    while True:
      loop()
  except (Exception, KeyboardInterrupt) as e:
    try:
      from utility import print_error_msg
      print_error_msg(e)
    except ImportError:
      print("please update to latest firmware")

