import argparse
import serial
from serial.tools import list_ports
import time
import math
import random
import csv
from datetime import datetime
from collections import deque
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import re

def get_args():
    parser = argparse.ArgumentParser(description= "Reusable Serial Logger")

    # flags we can type in the terminal
    parser.add_argument("--port", default= "auto", help= "COM port (ex. COM3 or /dev/cu.MCU)")
    parser.add_argument("--baud", type= int, default= 9600, help= "baud rate")
    parser.add_argument("--labels", default= "CH1, CH2", help= "comma-separated channel names (ex. V_in, V_out)")
    parser.add_argument("--sim", action="store_true", help="simulate fake sensor data")
    parser.add_argument("--log", action="store_true", help="save data to a CSV file")
    parser.add_argument("--out", default="serial_log.csv", help="output CSV filename")
    parser.add_argument("--overwrite", action="store_true", help= "overwrite csv file instead of appending")
    parser.add_argument("--timestamp", action="store_true", help="record timestamp in CSV")
    parser.add_argument("--elapsed", action= "store_true", help= "record elapsed seconds in CSV")
    parser.add_argument("--plot", action="store_true", help="show live serial plotter")
    parser.add_argument("--colors", default=None, help="comma-separated line colors (ex. red, blue)")
    parser.add_argument("--sep", default=",", help="set delimiter character of UART data (default: ',')")

    return parser.parse_args()

def find_serial_port():
    for port in list_ports.comports():
        if "usb" in port.device.lower():
            return port.device
        if "com" in port.device.lower():
            return port.device
    return None

def read_input(ser, sep=","):
    if ser.in_waiting == 0: # check if any bytes have arrived in the USB buffer
        return None
    line = ser.readline().decode("utf-8", errors="ignore").strip()
    values = []
    for part in line.split(sep):
        match = re.search(r"[-+]?(?:\d+\.?\d*|\.\d+)", part) # grabs the number even if units/labels are attached (ex. "2.502 V")
        if match:
            values.append(float(match.group()))
    return values if values else None

def read_sim(num_channels): # simulate live data
    t = time.time() 
    values = [round(math.sin(t + i) + random.uniform(-0.1, 0.1), 3) for i in range(num_channels)]
    return values

def main ():
    args = get_args()
    labels = [label.strip() for label in args.labels.split(",")] # turns "CH1,CH2" into ["CH1", "CH2"]
    custom_colors = [c.strip() for c in args.colors.split(",")] if args.colors else []
    ser = None

    if not args.sim: # only open the port if not in simulation mode
        try:
            if args.port == "auto":
                args.port = find_serial_port()
            if args.port is None:
                raise serial.SerialException
            ser = serial.Serial(args.port, args.baud, timeout= 1)
            time.sleep(2) # wait 2s for auto-reset on connect
            ser.reset_input_buffer() # wipe out any garbage bytes during bootup
            print(f"Connected to {args.port} at {args.baud} baud..")
        except serial.SerialException as e:
            print(f"\nError: No device connected.")
            print("Check USB connection, pass --port <name>, or use --sim to test without hardware.")
            return

    print(f"Listening for {labels}... (Press Ctrl + C to stop)")

    # csv logging setup if --log was passed
    csv_file = None 
    writer = None

    if args.log:
        if args.overwrite:
            csv_file= open(args.out, mode = "w", newline="")
        else:
            csv_file= open(args.out, mode = "a", newline="")

        writer= csv.writer(csv_file)

        if csv_file.tell() == 0: # if the file is brand new, write the column headers first
            prefix = []
            if args.elapsed:
                prefix.append("Time Elapsed")
            if args.timestamp:
                prefix.append("Timestamp")
            writer.writerow(prefix + labels)
        print (f"Logging data to {args.out}...")

    start_time = time.time()

    def grab_and_log():
        if args.sim:
            values = read_sim(len(labels))
        else:
            values = read_input(ser, args.sep)
        if values is None or len(values) != len(labels): # skip if nothing arrived or if the number of values doesn't match our labels
            return None
        
        print(f"Received: {values}")

        if writer is not None:
            prefix = []
            if args.elapsed:
                prefix.append(round(time.time() - start_time, 3))
            if args.timestamp:
                prefix.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            writer.writerow(prefix + values)
            csv_file.flush()
        return values

    try:
        if args.plot:
            buffers = [deque(maxlen=100) for _ in labels]  # create one rolling 100 point buffer per channel for live plotter

            fig, ax = plt.subplots()
            lines = []
            for idx, label in enumerate(labels):
                color = custom_colors[idx] if idx < len(custom_colors) else None
                line, = ax.plot([], [], label=label.strip(), color=color, linewidth=2)
                lines.append(line)
            
            ax.set_title("Live Serial Data")
            ax.set_xlabel("Samples")
            ax.set_ylabel("Value")
            ax.legend(loc="upper left")
            ax.grid(True, linestyle="--", alpha= 0.5)
            ax.margins(y=0.02)

            # this function runs every 100ms
            sample_count = 0
            def update(frame):
                nonlocal sample_count
                new_samples = []

                if args.sim:
                    values = grab_and_log()
                    if values is not None:
                        new_samples.append(values)
                else:
                    while ser.in_waiting > 0:
                        values = grab_and_log()
                        if values is not None:
                            new_samples.append(values)

                if new_samples:
                    for values in new_samples:
                        sample_count += 1
                        for buf, val in zip(buffers, values):
                            buf.append(val)
                    x_vals = range(sample_count - len(buffers[0]) + 1, sample_count + 1)
                    for buf, line in zip(buffers, lines):
                        line.set_data(x_vals, buf)
                    ax.set_xlim(x_vals[0], max(x_vals[-1], 10))
                    ax.relim()
                    ax.autoscale_view(scalex=False, scaley=True)
                return lines
            
            ani = animation.FuncAnimation(fig, update, interval=100, cache_frame_data=False)
            plt.show()
        else:
            while True:
                if args.sim:
                    grab_and_log()
                else:
                    while ser.in_waiting > 0:
                        grab_and_log()
                time.sleep(0.05)   

    except KeyboardInterrupt:
        print("\nStopping...")

    finally:  # only close the serial port if it was used
        if ser is not None:
            ser.close()
            print("Serial Port Closed")
        if csv_file is not None:
            csv_file.close()
            print("CSV file closed")

if __name__ == "__main__":
    main()

