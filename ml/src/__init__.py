"""RCIS road-anomaly ML pipeline (Member 2).

Modules:
    preprocessing  - load RoadSens-4M sessions, map labels, cut labelled windows
    features       - per-window statistical features (shared by training and inference)
    train          - session-grouped training of the Random Forest baseline
    evaluate       - per-class metrics, macro-F1, confusion matrix
    inference      - public prediction interface used by the backend
"""
