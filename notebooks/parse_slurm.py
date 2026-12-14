import pandas as pd
import numpy as np
from scipy.stats import shapiro, kruskal
import statsmodels.api as sm
import matplotlib.pyplot as plt
import seaborn as sns
from cliffs_delta import cliffs_delta
from statsmodels.stats.multitest import multipletests
import scikit_posthocs as sp   # pip install scikit-posthocs
import itertools

def time_str_to_seconds(time_str):
    # Initialize days to 0
    days = 0
    
    # Check if day part exists
    if '-' in time_str:
        days_part, time_part = time_str.split('-', 1)
        days = int(days_part)
    else:
        time_part = time_str
    
    # Split time part by colon
    parts = time_part.split(':')
    
    # Initialize hours, minutes, seconds, milliseconds
    hours = 0
    minutes = 0
    seconds = 0
    milliseconds = 0
    
    # Parse based on number of parts
    if len(parts) == 3:
        # Format: HH:MM:SS.mmm or HH:MM:SS
        hours = int(parts[0])
        minutes = int(parts[1])
        sec_part = parts[2]
    elif len(parts) == 2:
        # Format: MM:SS.mmm or MM:SS
        minutes = int(parts[0])
        sec_part = parts[1]
    elif len(parts) == 1:
        # Format: SS.mmm or SS
        sec_part = parts[0]
    else:
        raise ValueError(f"Invalid time format: {time_str}")
    
    # Handle seconds and milliseconds
    if '.' in sec_part:
        sec_str, ms_str = sec_part.split('.', 1)
        seconds = int(sec_str)
        # Convert milliseconds string to int (pad or truncate to 3 digits)
        ms_str = (ms_str + "000")[:3]
        milliseconds = int(ms_str)
    else:
        seconds = int(sec_part)
    
    # Calculate total seconds including milliseconds as fractional seconds
    total_seconds = (
        days * 24 * 3600 +
        hours * 3600 +
        minutes * 60 +
        seconds +
        milliseconds / 1000.0
    )
    
    return total_seconds  

# ----- FUNCTIONS TO READ THE DATASET ----- # 
# Functions for parsing the files
def extract_workflow(df):
    # This function gets the entries referring to batches
    # and extracts the corresponding workflow from the job entry
    batches = df[df['JobID'].str.contains('batch', regex=True)]

    for i, row in batches.iterrows():
        jobid = row.JobID.split('.')[0] # extracts di ID
        # find the job entry in the dataframe including all the entries
        jobrow = df[df['JobID'] == jobid]
        # extract the workflow from job name
        workflow = jobrow['JobName'].item().split('-')[0]

        # substitute JobName with the workflow
        row['JobName'] = workflow
        row['JobID'] = jobid

    return batches.rename(columns={'JobName': 'Workflow'})

#def parse(path):
#    df = pd.read_csv(path, header=None, delimiter=r"\s+")
#    df.columns =  list(df.loc[0]) # set headers
#    ## gets completed entries
#    df = df[(df['State'] == 'COMPLETED')]
#    return extract_workflow(df)

def parse(path): # takes a file as input and returns a dataframe
    headers = ['Workflow', 'ConsumedEnergy', 'Elapsed', 'AveRSS', 'SystemCPU', 'UserCPU', 'NCPUS']
    rows = []
 
    with open(path, encoding='utf8') as f:
        previous_row = []
        # For each row in the file
        for i, line in enumerate(f):
            if i == 0:
                header = line # discards SLURM headers
                continue
 
            splitted = line.split()  
            # Checks the state of the run and whether it is a batch
            if splitted and ("COMPLETED" in splitted) and ('batch' in splitted[0]):
                systemCPU = time_str_to_seconds(splitted[12])
                userCPU = time_str_to_seconds(splitted[13])
                elapsed = time_str_to_seconds(splitted[15])
                ncpus = float(splitted[16])

                aveCPU = ((userCPU + systemCPU) * 100) / (elapsed * ncpus)  
 
                row = {
                    'Workflow': previous_row[1].split('-')[0],
                    'SystemCPU': systemCPU,
                    'UserCPU': userCPU,
                    'Elapsed': elapsed,
                    'ConsumedEnergy': convert_to_mega_joule(splitted[7]),
                    'AveRSS': convert_to_gb(splitted[8]),
                    'NCPUS': int(ncpus),
                    'AveCPU': aveCPU
                }
 
                rows.append(row)
            else:
                previous_row = splitted
 
        return pd.DataFrame(rows)

def read_dataset(files):
    '''
    1-Converts the content of the files to a format convient for manipulation 
    2-Concats the content of the files  
    '''
    dfs = [parse(f) for f in files]
    return pd.concat(dfs, ignore_index=True)
    
# ----- FUNCTIONS TO FILTER THE DATASET ----- # 
def convert_to_hours(time_str):
    d = 0
    
    if '-' in time_str:
        d = time_str.split('-')
        time_str = d[1]
        d = int(d[0])
    
    time_str = time_str.replace('.', ':')
    time = time_str.split(':')

    if(len(time) == 4):
        h, m, s, ms = list(map(int, time_str.split(':')))
        total_hours = h + m / 60 + s / 3600 + ms / 360000
        return total_hours + (d * 24)

    h, m, s = list(map(int, time_str.split(':')))
    total_hours = h + m / 60 + s / 3600
    return total_hours + (d * 24)

def remove_unit(string):
    if 'M' in string:
        return string.replace('M', '')
    # elif 'K' in string:
    return string.replace('K', '')

def convert_to_gb(memory_str):
    return float(remove_unit(memory_str)) * (10**-6)

def convert_to_mega_joule(energy_str):
    return remove_unit(energy_str)

def get_data(data, workflow="daa"):
    output = data[data['Workflow'] == workflow][
        ['JobID', 'ConsumedEnergy', 'Elapsed', 'AveRSS', 'SystemCPU', 'UserCPU', 'NCPUS']
    ]

    output['ConsumedEnergy'] = output["ConsumedEnergy"].apply(convert_to_mega_joule)
    output['Elapsed'] = output["Elapsed"].apply(convert_to_hours)
    output['AveRSS'] = output["AveRSS"].apply(convert_to_gb)

    # calculate average CPU usage per JOB
    output["SystemCPU"] = output["SystemCPU"].apply(convert_to_hours)
    output["UserCPU"] = output["UserCPU"].apply(convert_to_hours)
    output["NCPUS"] = output["NCPUS"].apply(float)
    output['AveCPU'] = (output["UserCPU"] + output["SystemCPU"]) * 100 / (output['Elapsed'] * 32)

    # Convert Data
    return output.astype({
        'ConsumedEnergy': float, 'Elapsed': float, 'AveRSS': float, 'SystemCPU': float,
        'UserCPU': float, 'AveCPU':float, "NCPUS": int
    })

def get_group(data, workflow="daa", ncpus=4):
    return data[(data["NCPUS"] == str(ncpus)) & (data['Workflow'] == workflow)]

def get_cpus(data, ncpus=4):
    return data[data["NCPUS"] == ncpus]

def get_node(data, node='gl5'):
    return data[data.iloc[:, 3] == node]

# remove outliers for each number of vCPUs
def remove_outliers(data, threshold=3, column='Elapsed'):
    # check if data contains 'NCPUS'
    if 'NCPUS' not in data.columns:
        raise KeyError('NCPUS not found')

    result = []
    for cpus in [4, 8, 16, 32]:
        # retrieve the data chunk corresponding to cpus
        chunk = data[data['NCPUS'] == cpus]

        # remove outliers for the given column(s)
        filtered_chunk = z_score(
            chunk,
            column,
            threshold=threshold
        ).reset_index(drop=True)

        result.append(filtered_chunk)

    return pd.concat(result, axis=0, ignore_index=True)


# remove outliers using the z-score method
def z_score(data, column, threshold=3):
    # accept a single column name or a list of column names
    columns = [column] if isinstance(column, str) else list(column)

    subset = data[columns]
    z_scores = np.abs((subset - subset.mean()) / subset.std())

    # keep a row only if it is within the threshold in ALL columns
    mask = (z_scores < threshold).all(axis=1)
    return data[mask]


# ----- DATA ANALYSIS ----- # 
def kruskal_by_workflow(data, columns, block="Workflow", group="NCPUS"):
    rows, posthoc = [], {}
    for column in _as_list(columns):
        for wf, d in data.groupby(block):
            d = d[[group, column]].dropna()
            samples = [g[column].values for _, g in d.groupby(group)]
            H, p = kruskal(*samples)
            n, k = len(d), len(samples)
            eps2 = (H - k + 1) / (n - k)          # epsilon-squared effect size
            rows.append({'METRIC': column, block: wf, 'H': H, 'PVALUE': p,
                         'EPS2': eps2, 'N': n})
            ## posthoc[(column, wf)] = sp.posthoc_dunn(d, val_col=column,
            #                                        group_col=group, p_adjust='holm')
            posthoc[(column, wf)] = sp.posthoc_conover(d, val_col=column, group_col=group, p_adjust='holm')
    
    res = pd.DataFrame(rows)
    res['P_HOLM'] = multipletests(res['PVALUE'], method='holm')[1]
    return res, posthoc
    
def _as_list(columns):
    return [columns] if isinstance(columns, str) else list(columns)

def test_normality(data, columns="ConsumedEnergy", block="Workflow"):
    rows = []
    for column in _as_list(columns):
        for (wf, cpus), g in data.groupby([block, 'NCPUS']):
            values = g[column].dropna()
            stat, p = shapiro(values) if len(values) >= 3 else (float('nan'),) * 2
            rows.append({'METRIC': column, block: wf, 'NCPUS': cpus,
                         'N': len(values), 'STAT': stat, 'PVALUE': p})
    return pd.DataFrame(rows)


def generate_qq(data: pd.DataFrame, columns="ConsumedEnergy", cpu_counts=[4, 8, 16, 32]):
    columns = _as_list(columns)
    fig, axes = plt.subplots(len(columns), len(cpu_counts),
                             figsize=(4 * len(cpu_counts), 3.5 * len(columns)),
                             squeeze=False)
    for i, column in enumerate(columns):
        for j, cpus in enumerate(cpu_counts):
            ax = axes[i, j]
            values = data.loc[data['NCPUS'] == cpus, column].dropna()
            if len(values) < 2:
                ax.set_axis_off()
                continue
            sm.qqplot(values, line='45', fit=True, ax=ax)
            ax.set_title(f'{column} | NCPUS={cpus}')
    fig.tight_layout()
    plt.show()

def calc_groups_improvement(data: pd.DataFrame, column="ConsumedEnergy"):
    result = []
    # functions to calculate the improvement and the delta
    improv = lambda x,y: ((y - x) / x) * 100 
    delta = lambda x,y: (y - x)

    cpus = [4, 8, 16, 32]
    groups = [(cpus[i], cpus[i+1]) for i in range(len(cpus)-1)]
    groups.append((4, 32))

    for group in groups:
        chunk0 = data[data['NCPUS'] == group[0]][column]
        chunk1 = data[data['NCPUS'] == group[1]][column]

        median_improv = improv(
            chunk1.median(), chunk0.median()
        )

        median_delta = delta(
            chunk1.median(), chunk0.median() 
        )

        mean_improv = improv(
            chunk1.mean(), chunk0.mean() 
        )

        mean_delta = delta(
            chunk1.mean(), chunk0.mean()
        )

        result.append({
            'CPU-GROUPS' : group, 
            'Median Improvement': median_improv,
            'Median Delta': median_delta,
            'Mean Improvement': mean_improv,
            'Mean Delta': mean_delta
        })

    return pd.DataFrame(result)


def cliffs_delta(x, y):
    """Cliff's delta: P(X > Y) - P(X < Y). Ranges from -1 to 1."""
    x, y = np.asarray(x), np.asarray(y)
    diff = x[:, None] - y[None, :]          # every x compared with every y
    return (np.sum(diff > 0) - np.sum(diff < 0)) / (len(x) * len(y))

def cliffs_magnitude(d):
    """Thresholds from Romano et al. (2006)."""
    d = abs(d)
    if d < 0.147: return "negligible"
    if d < 0.33:  return "small"
    if d < 0.474: return "medium"
    return "large"

def cliffs_by_workflow(data, columns, block="Workflow", group="NCPUS"):
    rows = []
    for column in _as_list(columns):
        for wf, d in data.groupby(block):
            d = d[[group, column]].dropna()
            levels = sorted(d[group].unique())
            for a, b in itertools.combinations(levels, 2):
                x = d.loc[d[group] == a, column]
                y = d.loc[d[group] == b, column]
                delta = cliffs_delta(x, y)
                rows.append({'METRIC': column, block: wf,
                             'PAIR': f'{a} vs {b}',
                             'DELTA': delta,
                             'MAGNITUDE': cliffs_magnitude(delta)})
    return pd.DataFrame(rows)
