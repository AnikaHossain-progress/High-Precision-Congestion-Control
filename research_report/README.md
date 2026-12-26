# Congestion Control Research Report

Research title: Workload-Aware Benchmarking and Parameter Optimization of Congestion Control Algorithms in Datacenter Networks.

## Overview
This project evaluates DCQCN, HPCC and TIMELY using datacenter network simulation.

## Experiments
- NSU 16-host cluster
- 320-host datacenter
- ECN parameter sensitivity
- Multi-seed workload comparison
- CNP feedback analysis
- Link-failure and queue redistribution
- PFC and queue behavior

## Contents
- report.tex: LaTeX research report
- Python scripts: Analysis and plotting
- CSV files: Experiment data
- PNG files: Result plots
- workloads/: Workload inputs

## Compile
Run from this folder:
pdflatex report.tex
pdflatex report.tex

## Scope
RoCEv2-inspired lossless Ethernet simulation. Standards compliance is not claimed.
