@echo off
title ScholasticPulse V4 — Isolated Test Sandbox
cd /d "D:\THARUN PROJECT\VERSION_4_WORKPLACE"
pythonw "D:\THARUN PROJECT\VERSION_4_WORKPLACE\study_balancer.py"
if %ERRORLEVEL% NEQ 0 (
    python "D:\THARUN PROJECT\VERSION_4_WORKPLACE\study_balancer.py"
)
