# target=/etc/supervisor/conf.d/{{app_name}}/scheduler.conf
# owner=root
# mode=644

[program:{{app_name}}_scheduler]
directory={{app_dir}}
command={{app_dir}}/bin/service/scheduler.sh
user={{user}}
autostart=true
autorestart=true
stdout_logfile={{log_dir}}/{{app_name}}/scheduler.log
stderr_logfile={{log_dir}}/{{app_name}}/scheduler.err
