# Serial Telemetry

modular CLI UART data logger and live/CSV plotter in Python

## Features
- Serial Logger (logger.py): Input & auto detect serial ports, handles buffer cleanup, parses numeric values from labels with regex (ex. 2.5V = "2.5"), and supports simulation of fake sensor data for testing without hardware
- CSV Logging (logger.py): Logs CSV data, ability to append & overwrite existing files, captures timestamp or elapsed seconds along with data
- Live & Post-Capture plotting: Real-time rolling serial plotter via logger.py, multi-file CSV comparison via plotter.py with customizable title, labels, axes & range, and optional reference ideal slope or horizontal lines

## Command Examples
- Test live plotting without hardware:

  python logger.py --sim --plot --labels "CH1,CH2" --colors "crimson,navy"

- Log UART telemetry including timestamps to CSV with auto port detection:

  python logger.py --baud 9600 --labels "V_in,V_out" --log --timestamp --elapsed --out sweep.csv

- Plot single & multi-file CSV data against ideal slopes and an expected ceiling

  python plotter.py 1xsweep.csv 2xsweep.csv --x V_in --slope 1,2 --hline 4.4:Ceiling --save comparison.png --colors "indigo,darkorange"

## Notes
- Run "python logger.py -h" or "python plotter.py -h" to see all available flags
- Built as a reusable test utility after using one-off scripts to test circuit data and realizing I didn't want to give myself an aneurysm tweaking several lines of code every time I test something new
- A couple CSV files are included in test_data if you'd like to try out the plotter and don't have prior data

## Output Examples
| Live Serial Data | Simulated Serial Data | Test Plot |
| :---: | :---: | :---: |
| ![Live Data](assets/live_serial.png) | ![Simulated Data](assets/sim_live_serial.png) | ![Plotted Data](assets/test_graph.png) ||
