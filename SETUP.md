# Palay & Corn Harvest Dashboard Setup

Use **Windows Command Prompt** for the commands below.

## 1. Install Python 3.13

Install the [Python Install Manager for Windows](https://www.python.org/downloads/windows/) if you do not already have it. Open a new Command Prompt, install Python 3.13, and verify the version.

```cmd
py install 3.13
py -3.13 --version
```

If the second command already reports Python 3.13, you can skip the install command.

## 2. Open the project and create its environment

```cmd
cd /d D:\corn_fertilizer_dashboard\palay_corn_harvest
dir dashboard.py requirements.txt
py -3.13 -m venv .venv
```

Skip the environment creation command if this folder already has a working `.venv`. The commands below use that environment directly.

## 3. Install Streamlit and the other dependencies

```cmd
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit --version
```

## 4. Start the dashboard

```cmd
.venv\Scripts\python.exe -m streamlit run dashboard.py --server.port 8503
```

Open [localhost:8503](http://localhost:8503) if a browser tab does not open automatically. Keep Command Prompt open while using the dashboard. Press **Ctrl+C** to stop it. For later runs, return to the project folder and use the same launch command.

## Data and troubleshooting

The dashboard requires internet access to load its only data source, the Excel workbook from [miryl11/Palay](https://github.com/miryl11/Palay). It caches the workbook data for one hour.

If Streamlit reports `No module named streamlit`, repeat Step 3 from the project folder. If the port is already in use, stop the earlier session or specify a different port with `--server.port`.

