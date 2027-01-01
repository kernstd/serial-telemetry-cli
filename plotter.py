import argparse
import csv
import matplotlib.pyplot as plt

def get_args():
    parser = argparse.ArgumentParser(description="Plot one or more CSV files")
    
    # nargs="+" means "1 or more files" -> args.files becomes a list like ["a.csv", "b.csv"]
    parser.add_argument("files", nargs="+", help="add multiple CSV files to plot on 1 graph")
    parser.add_argument("--x", default="auto", help="CSV column name attached to x-axis (default: auto) (ex. V_in)")
    parser.add_argument("--xlabel", default=None, help="custom x-axis label")
    parser.add_argument("--ylabel", default=None, help="custom y-axis label")
    parser.add_argument("--names", default=None, help="comma-separated legend names for each file")
    parser.add_argument("--title", default=None, help="custom graph title")
    parser.add_argument("--xlim", default=None, help="x-axis range (e.g. 0,5)")
    parser.add_argument("--ylim", default=None, help="y-axis range (e.g. 0,5)")
    parser.add_argument("--slope", default=None, help="comma-separated ideal slope lines through origin (e.g. 1,2)")
    parser.add_argument("--hline", default=None, help="horizontal reference line y = (ex. --hline 4 or --hline 4:Ceiling)")
    parser.add_argument("--colors", default=None, help="comma-separated line colors (ex. blue, red)")
    parser.add_argument("--save", default=None, help="save PNG in addition to showing")

    return parser.parse_args()

def load_csv(filename):
    with open(filename, mode="r", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader) # grab the very first row as our list of column headers  
        columns = [[] for _ in headers] # create one empty list for each header column

        for row in reader: # loop through every remaining row in the CSV
            if not row: # skip any blank lines at the bottom of the file
                continue
            for col_list, val in zip(columns, row):
                try:
                    col_list.append(float(val)) # convert numbers to float so matplot can plot them
                except ValueError: # keep text strings (like "2026-12-31 11:59:59") as-is
                    col_list.append(val)
    return headers, columns

def main():
    args = get_args()

    if args.names is not None: # prepare custom legend names if --names was passed, otherwise use filenames
        custom_names = [name.strip() for name in args.names.split(",")]
    else:
        custom_names = []

    if args.colors is not None:
        custom_colors = [c.strip() for c in args.colors.split(",")]
    else:
        custom_colors = []


    fig, ax = plt.subplots()
    x_label = args.xlabel if args.xlabel else "Input"
    y_label = args.ylabel if args.ylabel else "Output"
    y_header = set()
    line_idx = 0

    for file_idx, filename in enumerate(args.files): # loop through every CSV file passed in the terminal
        headers, columns = load_csv(filename)

        # pick x-axis data for this file
        x_col_index = None
        if args.x == "auto":
            if "Time Elapsed" in headers:
                x_col_index = headers.index("Time Elapsed")
                x_data = columns[x_col_index]
                if not args.xlabel:
                    x_label = "Time Elapsed (s)"
            else:
                x_data = list(range(len(columns[0])))
        else:
            if args.x not in headers:
                print(f"Error: Column '{args.x}' not found in {filename}. Available: {headers}")
                return
            x_col_index = headers.index(args.x)
            x_data = columns[x_col_index]
            if not args.xlabel:
                x_label = args.x

        # plot every remaining numeric column from this file
        for col_idx, (header, col_data) in enumerate(zip(headers, columns)):
            if col_idx == x_col_index:
                continue
            if col_data and isinstance(col_data[0], str):
                continue

            y_header.add(header.strip())

            # decide what label to show in the legend:
            if file_idx < len(custom_names):
                label = custom_names[file_idx]
            elif len(args.files) > 1:
                label = f"{filename} ({header.strip()})"
            else:
                label = header.strip()

            color = custom_colors[line_idx] if line_idx < len(custom_colors) else None
            ax.plot(x_data, col_data, label=label, color=color, linewidth=2)
            line_idx += 1

    # set titles, labels, and show the combined plot
    default_title = f"Recorded Data: {', '.join(args.files)}"
    ax.set_title(args.title if args.title else default_title)
    ax.set_xlabel(x_label)
    if not args.ylabel and len(y_header) == 1:
        y_label = next(iter(y_header))

    ax.set_ylabel(y_label)
    ax.grid(True, linestyle="--", alpha=0.5)

    if args.xlim:
        xmin, xmax = [float(v) for v in args.xlim.split(",")]
        ax.set_xlim(xmin, xmax)

    if args.ylim:
        ymin, ymax = [float(v) for v in args.ylim.split(",")]
        ax.set_ylim(ymin, ymax)

    # draw ideal gain slopes through (0,0) if --slope was passed (e.g. --slope 1,2)
    if args.slope:
        x_min, x_max = ax.get_xlim()
        styles = ["--", ":", "-."]
        for idx, s_str in enumerate(args.slope.split(",")):
            m = float(s_str.strip())
            style = styles[idx % len(styles)]
            ax.plot([x_min, x_max], [m * x_min, m * x_max], linestyle=style, color="gray", alpha=0.8, label=f"Ideal {s_str.strip()}x")

    # draw a horizontal ceiling/floor line if --hline was passed 
    if args.hline:
        parts = args.hline.split(":", 1)
        y_val = float(parts[0])
        h_label = parts[1].strip() if len(parts) > 1 else f"Ref ({y_val})"
        ax.axhline(y=y_val, linestyle="-.", color="gray", alpha=0.8, label=h_label)

    ax.legend(loc="best")
    plt.tight_layout()

    if args.save:
        plt.savefig(args.save, dpi=300, bbox_inches="tight")
        print(f"Saved plot to {args.save}")
    plt.show()

if __name__ == "__main__":
    main()
