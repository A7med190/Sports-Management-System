bind 0.0.0.0:8000
workers 4
timeout 120
accesslog -
errorlog -
log-level info
proc_name sports_management
worker_class sync
