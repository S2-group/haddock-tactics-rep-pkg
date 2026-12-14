#!/usr/bin/env python
# coding: utf-8
import pandas as pd
import re, sys, glob, os
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

CPU_FREQ_FILE = 'cpu.csv'
CPU_UTILIZATION_FILE = 'cpu_utilization.csv'
MEM_UTILIZATION_FILE = 'memory.csv'
STEPS_FILE = 'steps.csv'

def set_globals(path):
    global DIRPATH, labels, midpoints, CONFIG, steps_df
    DIRPATH = path
    # returns a df with haddock modules and their execution timestamp
    steps_df = pd.read_csv(f"{DIRPATH}/{STEPS_FILE}")
    steps_df['timestamp'] = pd.to_datetime(steps_df['timestamp'])
    CONFIG = os.path.basename(DIRPATH)
    # Create a list of labels and midpoints for the top x-axis
    labels = []
    midpoints = []
    for index in range(0, len(steps_df), 2):
        step_start = steps_df.loc[index, 'timestamp']
        step_end = steps_df.loc[index + 1, 'timestamp'] if index < len(steps_df) - 1 else steps_df['Timestamp'].max()
        duration = step_end - step_start
        duration_str = format_timedelta(duration)
        midpoint = step_start + (step_end - step_start) / 2
        midpoints.append(midpoint)
        labels.append(f"{steps_df.loc[index, 'module']} ({duration_str})")

def format_timedelta(td):
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}:{minutes}:{seconds:02}"

def merge_with_steps(file):
    # Load CSV files into dataframes
    cpu_df = pd.read_csv(file)
    # Convert 'Timestamp' columns to datetime objects
    cpu_df['Timestamp'] = pd.to_datetime(cpu_df['Timestamp'])
    # Merge dataframes on the closest timestamp
    merged_df = pd.merge_asof(cpu_df, steps_df, left_on='Timestamp', right_on='timestamp', direction='backward')
    # Drop redundant timestamp column
    merged_df = merged_df.drop(columns='timestamp')
    # Fill NaN values in 'event' column with a placeholder value
    merged_df['event'] = merged_df['event'].fillna('N/A')
    # Display the merged dataframe
    return cpu_df, merged_df

def gen_avg_frequency_plot():
    global cpu_freq_df, cpu_freq_merged_df
    num_data_points = 160
    num_ticks = 8
    
    cpu_freq_df, cpu_freq_merged_df = merge_with_steps(f"{DIRPATH}/{CPU_FREQ_FILE}")
    
    field_name = 'CPU MHz'
    data_df = cpu_freq_df
    y_label = 'Average CPU MHz'
    title = 'Average CPU Frequency'
    pdf = "run_avg_cpu_freq.pdf"
    
    # Calculate the total duration in minutes
    duration_delta = data_df['Timestamp'].max() - data_df['Timestamp'].min()
    total_duration = duration_delta.total_seconds() / 60
    
    # Calculate the frequency in minutes
    freq = round(total_duration / num_data_points, 3)
    
    # Calculate average CPU MHz values in intervals based on the frequency
    avg_freq = data_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))[field_name].mean().reset_index()
    
    # Plot average CPU frequency with colored data points according to steps
    fig, ax1 = plt.subplots(figsize=(15, 6))
    
    ax1.plot(avg_freq['Timestamp'], avg_freq[field_name], marker='o', linestyle='-',
             label=f'{y_label}')
    
    # Set the second x-axis for steps
    ax2 = ax1.twiny()
    
    # Set the labels on the top x-axis
    ax2.set_xticks(midpoints)
    ax2.set_xticklabels(labels, rotation=75, fontsize=10, ha="left")
    
    # Format the x-axis date ticks
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M:%S'))
    
    # Set custom x-axis and y-axis ticks for better visualization
    x_ticks = pd.date_range(start=data_df['Timestamp'].min(), end=data_df['Timestamp'].max(), periods=num_ticks)
    x_ticks = x_ticks.union([data_df['Timestamp'].min()])
    ax1.set_xticks(x_ticks)
    
    # Trim the right and left part of the graph
    ax1.set_xlim(
        [steps_df['timestamp'].min() - pd.Timedelta(minutes=1), steps_df['timestamp'].max() + pd.Timedelta(minutes=1)])
    ax2.set_xlim(ax1.get_xlim())
    
    # Add vertical lines
    for index, row in steps_df.iterrows():
        if row.event == 'start':
            step_start = row['timestamp']
            ax1.axvline(x=step_start, color='r', linestyle='--', alpha=.5)  # Add vertical line at the start of each step
        else:
            step_end = row['timestamp']
            ax1.axvline(x=step_end, color='g', linestyle='--', alpha=.5)  # Add vertical line at the end of each step
    
    # Set labels and title
    ax1.set_xlabel('Timestamp')
    ax1.set_ylabel(y_label)
    ax1.legend()
    # plt.title(f"{CONFIG}: {title} ({freq}-min intervals, total duration: {format_timedelta(duration_delta)})")
    plt.title("HADDOCK Modules")
    
    # Show the plot
    plt.tight_layout()
    fig.savefig(f"{DIRPATH}/{pdf}", dpi=300)

def gen_avg_cpu_plot():
    global cpu_util_df, cpu_util_merged_df, cpu_util_df_all

    num_data_points = 160
    num_ticks = 8

    cpu_util_df, cpu_util_merged_df = merge_with_steps(f"{DIRPATH}/{CPU_UTILIZATION_FILE}")
    
    field_name = '%user_%system'
    
    cpu_util_df[field_name] = cpu_util_df['%user'] + cpu_util_df['%system']
    cpu_util_df_all = cpu_util_df[cpu_util_df['CPU'] == 'all']
    #print(list(cpu_util_df_all[field_name]))
    
    data_df = cpu_util_df_all
    y_label = 'Average CPU utilization %'
    title = 'Average CPU Utilization for all cores'
    pdf = "run_avg_cpu_util_all.pdf"
    
    # Calculate the total duration in minutes
    duration_delta = data_df['Timestamp'].max() - data_df['Timestamp'].min()
    total_duration = duration_delta.total_seconds() / 60
    
    # Calculate the frequency in minutes
    freq = round(total_duration / num_data_points, 3)
    
    # Calculate average CPU MHz values in intervals based on the frequency
    avg_freq = data_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))[field_name].mean().reset_index()
    
    # Plot average CPU frequency with colored data points according to steps
    fig, ax1 = plt.subplots(figsize=(15, 6))
    
    ax1.plot(avg_freq['Timestamp'], avg_freq[field_name], marker='o', linestyle='-',
             label=f'{y_label}')
    
    # Set the second x-axis for steps
    ax2 = ax1.twiny()
    
    # Set the labels on the top x-axis
    ax2.set_xticks(midpoints)
    ax2.set_xticklabels(labels, rotation=75, fontsize=10, ha="left")
    
    # Format the x-axis date ticks
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M:%S'))
    
    # Set custom x-axis and y-axis ticks for better visualization
    x_ticks = pd.date_range(start=data_df['Timestamp'].min(), end=data_df['Timestamp'].max(), periods=num_ticks)
    x_ticks = x_ticks.union([data_df['Timestamp'].min()])
    ax1.set_xticks(x_ticks)
    
    # Trim the right and left part of the graph
    ax1.set_xlim(
        [steps_df['timestamp'].min() - pd.Timedelta(minutes=1), steps_df['timestamp'].max() + pd.Timedelta(minutes=1)])
    ax2.set_xlim(ax1.get_xlim())
    
    # Add vertical lines
    for index, row in steps_df.iterrows():
        if row.event == 'start':
            step_start = row['timestamp']
            ax1.axvline(x=step_start, color='r', linestyle='--', alpha=.5)  # Add vertical line at the start of each step
        else:
            step_end = row['timestamp']
            ax1.axvline(x=step_end, color='g', linestyle='--', alpha=.5)  # Add vertical line at the end of each step
    
    # Set labels and title
    ax1.set_xlabel('Timestamp')
    ax1.set_ylabel(y_label)
    ax1.legend()
    # plt.title(f"{CONFIG}: {title} ({freq}-min intervals, total duration: {format_timedelta(duration_delta)})")
    plt.title("HADDOCK Modules")   

    # Show the plot
    plt.tight_layout()
    fig.savefig(f"{DIRPATH}/{pdf}", dpi=300)

def gen_avg_cpu_per_core():
    num_data_points = 30
    num_ticks = 8

    field_name = '%user_%system'
    idx_field_name = 'CPU'

    cpu_util_df_every = cpu_util_df[cpu_util_df['CPU'] != 'all']
    
    data_df = cpu_util_df_every
    y_label = 'Average CPU utilization %'
    title = 'Average CPU Utilization for every core'
    pdf = "run_avg_cpu_util_every.pdf"
    
    # Calculate the total duration in minutes
    duration_delta = data_df['Timestamp'].max() - data_df['Timestamp'].min()
    total_duration = duration_delta.total_seconds() / 60
    
    # Calculate the frequency in minutes
    freq = round(total_duration / num_data_points, 3)
    
    # Calculate average CPU MHz values in intervals based on the frequency
    avg_freq = data_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))[field_name].mean().reset_index()
    
    # Plot average CPU frequency with colored data points according to steps
    fig, ax1 = plt.subplots(figsize=(15, 6))
    
    # Loop over unique CPU values
    for cpu in cpu_util_df_every[idx_field_name].unique():
        # Filter the DataFrame for the current CPU
        data_df = cpu_util_df_every[cpu_util_df_every[idx_field_name] == cpu]
    
        # Calculate average CPU MHz values in intervals based on the frequency
        avg_freq = data_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))[field_name].mean().reset_index()
    
        ax1.plot(avg_freq['Timestamp'], avg_freq[field_name], marker='o', linestyle='-',
                 label=f'CPU {cpu} {field_name}')
    
    # Set the second x-axis for steps
    ax2 = ax1.twiny()
    
    # Set the labels on the top x-axis
    ax2.set_xticks(midpoints)
    ax2.set_xticklabels(labels, rotation=75, fontsize=10, ha="left")
    
    # Format the x-axis date ticks
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M:%S'))
    
    # Set custom x-axis and y-axis ticks for better visualization
    x_ticks = pd.date_range(start=data_df['Timestamp'].min(), end=data_df['Timestamp'].max(), periods=num_ticks)
    x_ticks = x_ticks.union([data_df['Timestamp'].min()])
    ax1.set_xticks(x_ticks)
    
    # Trim the right and left part of the graph
    ax1.set_xlim(
        [steps_df['timestamp'].min() - pd.Timedelta(minutes=1), steps_df['timestamp'].max() + pd.Timedelta(minutes=1)])
    ax2.set_xlim(ax1.get_xlim())
    
    # Add vertical lines
    for index, row in steps_df.iterrows():
        if row.event == 'start':
            step_start = row['timestamp']
            ax1.axvline(x=step_start, color='r', linestyle='--', alpha=.5)  # Add vertical line at the start of each step
        else:
            step_end = row['timestamp']
            ax1.axvline(x=step_end, color='g', linestyle='--', alpha=.5)  # Add vertical line at the end of each step
    
    # Set labels and title
    ax1.set_xlabel('Timestamp')
    ax1.set_ylabel(y_label)
    # ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    # ax1.legend()
    n_cores = cpu_util_df_every[idx_field_name].unique().shape[0]
    #plt.title(
    #    f"{CONFIG}: {title}, {n_cores} cores ({freq}-min intervals, total duration: {format_timedelta(duration_delta)})")
    plt.title("HADDOCK Modules")

    # Show the plot
    plt.tight_layout()
    fig.savefig(f"{DIRPATH}/{pdf}", dpi=300)

def gen_avg_mem_usage():
    global mem_util_df, mem_util_merged_df

    num_data_points = 160
    num_ticks = 8   

    mem_util_df, mem_util_merged_df = merge_with_steps(f"{DIRPATH}/{MEM_UTILIZATION_FILE}")
    
    field_name = '%memused'
    data_df = mem_util_df
    y_label = 'Memory used %'
    title = 'Average Memory Usage Over Time'
    pdf = "run_avg_mem_util.pdf"
    
    # Calculate the total duration in minutes
    duration_delta = data_df['Timestamp'].max() - data_df['Timestamp'].min()
    total_duration = duration_delta.total_seconds() / 60
    
    # Calculate the frequency in minutes
    freq = round(total_duration / num_data_points, 3)
    
    # Calculate average CPU MHz values in intervals based on the frequency
    avg_freq = data_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))[field_name].mean().reset_index()
    
    # Plot average CPU frequency with colored data points according to steps
    fig, ax1 = plt.subplots(figsize=(15, 6))
    
    ax1.plot(avg_freq['Timestamp'], avg_freq[field_name], marker='o', linestyle='-',
             label=f'{y_label}')
    
    # Set the second x-axis for steps
    ax2 = ax1.twiny()
    
    # Set the labels on the top x-axis
    ax2.set_xticks(midpoints)
    ax2.set_xticklabels(labels, rotation=75, fontsize=10, ha="left")
    
    # Format the x-axis date ticks
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M:%S'))
    
    # Set custom x-axis and y-axis ticks for better visualization
    x_ticks = pd.date_range(start=data_df['Timestamp'].min(), end=data_df['Timestamp'].max(), periods=num_ticks)
    x_ticks = x_ticks.union([data_df['Timestamp'].min()])
    ax1.set_xticks(x_ticks)
    
    # Trim the right and left part of the graph
    ax1.set_xlim(
        [steps_df['timestamp'].min() - pd.Timedelta(minutes=1), steps_df['timestamp'].max() + pd.Timedelta(minutes=1)])
    ax2.set_xlim(ax1.get_xlim())
    
    # Add vertical lines
    for index, row in steps_df.iterrows():
        if row.event == 'start':
            step_start = row['timestamp']
            ax1.axvline(x=step_start, color='r', linestyle='--', alpha=.5)  # Add vertical line at the start of each step
        else:
            step_end = row['timestamp']
            ax1.axvline(x=step_end, color='g', linestyle='--', alpha=.5)  # Add vertical line at the end of each step
    
    # Set labels and title
    ax1.set_xlabel('Timestamp')
    ax1.set_ylabel(y_label)
    ax1.legend()
    # plt.title(f"{CONFIG}: {title} ({freq}-min intervals, total duration: {format_timedelta(duration_delta)})")
    plt.title("HADDOCK Modules")   

    # Show the plot
    plt.tight_layout()
    fig.savefig(f"{DIRPATH}/{pdf}", dpi=300)

def gen_overall_plot():
    from sklearn.preprocessing import MinMaxScaler
    
    num_data_points = 160
    num_ticks = 8   

    data_df = mem_util_df
    y_label = 'Normalized Values'
    title = 'Normalized CPU MHz, CPU Utilization, and Memory Usage'
    pdf = "run_avg_normalized.pdf"
    
    # Initialize the scaler
    scaler = MinMaxScaler()
    
    # Calculate the total duration in minutes
    duration_delta = data_df['Timestamp'].max() - data_df['Timestamp'].min()
    total_duration = duration_delta.total_seconds() / 60
    
    # Calculate the frequency in minutes
    freq = round(total_duration / num_data_points, 3)
    
    # Calculate average values in intervals based on the frequency
    avg_freq_cpu = cpu_freq_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))['CPU MHz'].mean().reset_index()
    avg_util_all = cpu_util_df_all.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))[
        '%user_%system'].mean().reset_index()
    avg_mem_util = mem_util_df.groupby(pd.Grouper(key='Timestamp', freq=f'{freq}Min'))['%memused'].mean().reset_index()
    
    # Normalize the data
    avg_freq_cpu['CPU MHz'] = scaler.fit_transform(avg_freq_cpu[['CPU MHz']])
    avg_util_all['%user_%system'] = scaler.fit_transform(avg_util_all[['%user_%system']])
    avg_mem_util['%memused'] = scaler.fit_transform(avg_mem_util[['%memused']])
    
    # Plot average values with colored data points according to steps
    fig, ax1 = plt.subplots(figsize=(15, 6))
    
    ax1.plot(avg_freq_cpu['Timestamp'], avg_freq_cpu['CPU MHz'], marker='o', linestyle='-',
             label=f'Normalized CPU MHz')
    ax1.plot(avg_util_all['Timestamp'], avg_util_all['%user_%system'], marker='o', linestyle='-',
             label=f'Normalized CPU Utilization')
    ax1.plot(avg_mem_util['Timestamp'], avg_mem_util['%memused'], marker='o', linestyle='-',
             label=f'Normalized Memory Usage')
    
    # Set the second x-axis for steps
    ax2 = ax1.twiny()
    
    # Set the labels on the top x-axis
    ax2.set_xticks(midpoints)
    ax2.set_xticklabels(labels, rotation=75, fontsize=10, ha="left")
    
    # Format the x-axis date ticks
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M:%S'))
    
    # Set custom x-axis and y-axis ticks for better visualization
    x_ticks = pd.date_range(start=data_df['Timestamp'].min(), end=data_df['Timestamp'].max(), periods=num_ticks)
    x_ticks = x_ticks.union([data_df['Timestamp'].min()])
    ax1.set_xticks(x_ticks)
    
    # Trim the right and left part of the graph
    ax1.set_xlim(
        [steps_df['timestamp'].min() - pd.Timedelta(minutes=1), steps_df['timestamp'].max() + pd.Timedelta(minutes=1)])
    ax2.set_xlim(ax1.get_xlim())
    
    # Add vertical lines
    for index, row in steps_df.iterrows():
        if row.event == 'start':
            step_start = row['timestamp']
            ax1.axvline(x=step_start, color='r', linestyle='--', alpha=.5)  # Add vertical line at the start of each step
        else:
            step_end = row['timestamp']
            ax1.axvline(x=step_end, color='g', linestyle='--', alpha=.5)  # Add vertical line at the end of each step
    
    # Set labels and title
    ax1.set_xlabel('Timestamp')
    ax1.set_ylabel(y_label)
    ax1.legend()
    #plt.title(f"{CONFIG}: {title} ({freq}-min intervals, total duration: {format_timedelta(duration_delta)})")
    plt.title("HADDOCK Modules")
    
    # Show the plot
    plt.tight_layout()
    fig.savefig(f"{DIRPATH}/{pdf}", dpi=300)

import re
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.transforms import offset_copy


# ---- shared settings ------------------------------------------------------
INTERVAL = "30s"        # same averaging interval for both figures
AX_WIDTH_IN = 5.0       # size of the plot area (axes), not of the whole figure
AX_HEIGHT_IN = 2.0      # -> the saved PDF is about the PeerJ text width (14.6 cm)
LEGEND_GAP_PT = 30      # distance of the legend below the x-axis, in points
LABEL_MIN_GAP = 1.0     # min. distance between module labels, in minutes

plt.rcParams.update({
    "font.size": 8,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "pdf.fonttype": 42,  # embed TrueType fonts (no Type 3 fonts in the PDF)
})


# ---- helpers ----------------------------------------------------------------
def _minutes(ts, t0):
    """Elapsed minutes since t0 (works for scalars and Series)."""
    ts = pd.to_datetime(ts)
    if isinstance(ts, pd.Series):
        return (ts - t0).dt.total_seconds() / 60
    return (ts - t0).total_seconds() / 60


def _resample(df, field, interval=INTERVAL):
    return (df.groupby(pd.Grouper(key="Timestamp", freq=interval))[field]
              .mean().reset_index().dropna())


def _short(label):
    """'flexref (0:14:38)' -> 'flexref (14:38)', 'seletop (0:0:01)' -> 'seletop (1 s)'."""
    m = re.match(r"(.+?) \((\d+):(\d+):(\d+)\)", label)
    if not m:
        return label
    name, h, mi, s = m.group(1), *map(int, m.groups()[1:])
    return f"{name} ({mi}:{s:02d})" if (h or mi) else f"{name} ({s} s)"


def _load_cpu_util():
    """Load the sar CPU utilization and add the %user + %system column."""
    global cpu_util_df, cpu_util_merged_df
    cpu_util_df, cpu_util_merged_df = merge_with_steps(f"{DIRPATH}/{CPU_UTILIZATION_FILE}")
    field = "%user_%system"
    cpu_util_df[field] = (pd.to_numeric(cpu_util_df["%user"], errors="coerce")
                          + pd.to_numeric(cpu_util_df["%system"], errors="coerce"))
    return cpu_util_df, field


def _new_fig():
    """Figure whose axes have a fixed size; labels and legend are added around it."""
    fig = plt.figure(figsize=(AX_WIDTH_IN, AX_HEIGHT_IN))
    ax = fig.add_axes([0, 0, 1, 1])
    return fig, ax


def _module_labels(ax, t0, min_gap=LABEL_MIN_GAP, fontsize=6.5):
    """Module names on top of the plot. Labels closer than `min_gap` minutes
    are pushed apart; a thin leader line points to the middle of each module."""
    names = [_short(l) for l in labels]
    xs = [_minutes(m, t0) for m in midpoints]
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    lo, hi = ax.get_xlim()

    adj, prev = {}, None                      # forward pass: push right
    for i in order:
        adj[i] = xs[i] if prev is None else max(xs[i], prev + min_gap)
        prev = adj[i]
    nxt = hi                                  # backward pass: stay inside the plot
    for i in reversed(order):
        adj[i] = min(adj[i], nxt)
        nxt = adj[i] - min_gap

    for i in order:
        ax.annotate(names[i],
                    xy=(xs[i], 1.0), xycoords=("data", "axes fraction"),
                    xytext=(adj[i], 1.08), textcoords=("data", "axes fraction"),
                    rotation=60, ha="left", va="bottom", fontsize=fontsize,
                    arrowprops=dict(arrowstyle="-", linewidth=0.4, color="0.4",
                                    shrinkA=0, shrinkB=0),
                    annotation_clip=False)


def _decorate(ax, t0, ylabel, extra_handles=()):
    """Module boundaries, module labels, axes, and legend below the x-axis."""
    for _, row in steps_df.iterrows():
        ax.axvline(_minutes(row["timestamp"], t0),
                   color="r" if row.event == "start" else "g",
                   linestyle="--", linewidth=0.6, alpha=0.6)

    ax.set_xlim(_minutes(steps_df["timestamp"].min(), t0) - 1,
                _minutes(steps_df["timestamp"].max(), t0) + 1)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Elapsed time (min)")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", linewidth=0.3, alpha=0.5)

    _module_labels(ax, t0)

    handles = list(extra_handles) + [
        Line2D([], [], color="r", linestyle="--", linewidth=0.8, label="Module start"),
        Line2D([], [], color="g", linestyle="--", linewidth=0.8, label="Module end"),
    ]
    # legend at a fixed distance (in points) below the bottom of the axes
    below = offset_copy(ax.transAxes, fig=ax.figure, y=-LEGEND_GAP_PT, units="points")
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0),
              bbox_transform=below, ncol=len(handles), frameon=False,
              handlelength=1.6, columnspacing=1.2, borderaxespad=0)


def _save(fig, pdf):
    # no tight_layout: the axes keep their size, the PDF grows to fit labels/legend
    fig.savefig(f"../figs/{pdf}", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)   # comment out to also display the figure in the notebook


# ---- Figure 3: overall CPU utilization -------------------------------------
def gen_avg_cpu_plot():
    df, field = _load_cpu_util()
    df = df[df["CPU"] == "all"]
    t0 = steps_df["timestamp"].min()

    fig, ax = _new_fig()
    avg = _resample(df, field)
    ax.plot(_minutes(avg["Timestamp"], t0), avg[field],
            marker="o", markersize=2, linewidth=0.9, color="tab:blue")
    _decorate(ax, t0, "CPU utilization (%)", extra_handles=[
        Line2D([], [], color="tab:blue", marker="o", markersize=2,
               linewidth=0.9, label="All vCPUs")])
    _save(fig, "run_avg_cpu_util_all.pdf")


# ---- Figure 4: utilization of every vCPU -----------------------------------
def gen_avg_cpu_per_core():
    df, field = _load_cpu_util()
    df = df[df["CPU"] != "all"]
    t0 = steps_df["timestamp"].min()

    fig, ax = _new_fig()
    for cpu in df["CPU"].unique():
        avg = _resample(df[df["CPU"] == cpu], field)
        ax.plot(_minutes(avg["Timestamp"], t0), avg[field],
                linewidth=0.5, color="0.45", alpha=0.45)
    mean = _resample(df, field)
    ax.plot(_minutes(mean["Timestamp"], t0), mean[field],
            linewidth=1.2, color="tab:blue")
    _decorate(ax, t0, "vCPU utilization (%)", extra_handles=[
        Line2D([], [], color="0.45", linewidth=0.8, alpha=0.6, label="Single vCPU"),
        Line2D([], [], color="tab:blue", linewidth=1.2, label="Mean over vCPUs")])
    _save(fig, "run_avg_cpu_util_every.pdf")


#gen_avg_cpu_plot()
#gen_avg_cpu_per_core()
