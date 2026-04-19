# Project #8: Multi-Switch Flow Table Analyzer


**NAME**: SHRUJAN N




**SRN**: PES1UG24CS624




This repository contains the source code and documentation for the "Multi-Switch Flow Table Analyzer" project, as part of the Computer Networks course (UE24CS252B).

## 1. Problem Statement & Objective

**Problem:** In a Software-Defined Network, the controller has a global view but needs a mechanism to monitor the state and performance of the data plane switches. A tool is required to analyze the flow tables within these switches to understand traffic patterns and rule utilization.

**Objective:** The goal of this project is to implement an SDN controller using Ryu that demonstrates two key functionalities:
1.  **Learning Switch:** Dynamically learn host locations (MAC addresses) and install explicit OpenFlow forwarding rules to establish network connectivity.
2.  **Flow Analyzer:** Periodically poll all connected switches to retrieve their flow tables, display detailed statistics for each rule, and provide dynamic updates on rule usage.

This project fulfills the goal of demonstrating controller-switch interaction, flow rule design, and network behavior observation.

## 2. Setup and Execution Steps

This project was developed and tested in a Virtual Machine running **Ubuntu 22.04 LTS**.

### A. Environment Setup (One-time only)
1.  **Install Prerequisite Tools:**
    ```bash
    sudo apt update
    sudo apt install git python3-pip python3-venv python3-dev mininet
    ```
2.  **Clone the Ryu Source Code:**
    ```bash
    git clone https://github.com/osrg/ryu.git
    cd ryu
    ```
3.  **Create and Activate a Python Virtual Environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```
4.  **Install Ryu and Compatible Dependencies:**
    *Note: Specific versions of `eventlet` and `dnspython` are required for compatibility with Python 3.10+.*
    ```bash
    pip install .
    pip install eventlet==0.33.1
    pip install "dnspython>=2.0.0,<=2.2.1"
    ```

### B. Running the Project
1.  **Open Terminal A** for the controller. Navigate to the project directory and activate the environment:
    ```bash
    # Navigate to the directory containing flow_analyzer.py
    cd /path/to/your/project
    # Activate the environment located inside the ryu clone
    source ryu/venv/bin/activate
    ```
2.  **Start the Controller:**
    ```bash
    ryu-manager flow_analyzer.py
    ```
3.  **Open Terminal B** for the network. Start Mininet with a multi-switch topology:
    ```bash
    sudo mn --controller=remote,ip=127.0.0.1 --mac --topo=linear,3
    ```
4.  In the Mininet prompt, generate traffic using `ping` or `iperf`.

## 3. Expected Output

When traffic is generated in the Mininet terminal, the controller terminal will display a formatted report of the flow tables from all connected switches every 10 seconds. This report includes packet/byte counts, match criteria, and the usage status of each rule. The counts will increase dynamically as long as traffic is flowing.

**Sample Output:**
```
----------------------------------------
Flow Table for Switch: 1
----------------------------------------
cookie  priority  packet_count  byte_count  match
------  --------  ------------  ----------  -----------------
000000         1            17        1610  OFPMatch(oxm_fields={'in_port': 1, 'eth_src': '00:00:00:00:00:01'})
  -> Status: ACTIVE
000000         1            18        1708  OFPMatch(oxm_fields={'in_port': 2, 'eth_src': '00:00:00:00:00:02'})
  -> Status: ACTIVE
----------------------------------------

... (similar output for Switch 2 and Switch 3) ...
```

## 4. Proof of Execution (Screenshots & Logs)

The following screenshots serve as logs and proof of execution, demonstrating the two required test scenarios. The output from the Ryu controller terminal directly shows the flow tables.

### Test Scenario 1: Normal Operation (Ping Traffic)

**Description:** This test demonstrates the core functionality and dynamic updating capability of the analyzer. A continuous `ping` is initiated between `h1` and `h2` in the 3-switch linear topology.

**Observation & Analysis:** The screenshot below captures the system in a steady state.
- **Terminal B (Right):** Shows the successful `ping` command, demonstrating basic connectivity and providing latency metrics. The initial high latency (~22 ms) followed by very low latency (<1 ms) is a clear indicator of the reactive rule installation by the controller.
- **Terminal A (Left):** Shows the analyzer's output. The `packet_count` and `byte_count` for the flow rules on each switch are clearly visible and were observed increasing with each 10-second update. The status of the rules is correctly identified as "ACTIVE". This demonstrates a clear working demo of Monitoring/Logging and fulfills the "Performance Observation" criteria for latency and flow table changes.

![Dynamic Analysis with Ping](screenshots/dynamic_analysis_ping.png)

### Test Scenario 2: High-Volume Throughput (iPerf Traffic)

**Description:** This test validates the analyzer's ability to handle and report on different traffic profiles, specifically focusing on throughput. An `iperf` test is run between `h1` and `h2`.

**Observation & Analysis:**
- **Terminal B (Right):** Shows the `iperf` command running, reporting a measured bandwidth. This directly addresses the "Throughput (iperf)" metric in the evaluation criteria.
- **Terminal A (Left):** Shows the corresponding analyzer output. Compared to the ping test, the `byte_count` is significantly higher and increases much more rapidly between reports. This correctly reflects the high-volume nature of `iperf` traffic and demonstrates the analyzer's ability to measure and interpret basic throughput metrics.

![High-Volume Analysis with iPerf](screenshots/high_volume_iperf.png)

```
