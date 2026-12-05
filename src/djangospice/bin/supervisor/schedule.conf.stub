# target=/etc/supervisor/conf.d/{{app_name}}/schedule.conf
# owner=root
# mode=644

[program:{{app_name}}_schedule]
directory={{app_dir}}
command={{app_dir}}/bin/service/schedule.sh
user={{user}}
autostart=true
autorestart=true
stdout_logfile={{log_dir}}/{{app_name}}/schedule.log
stderr_logfile={{log_dir}}/{{app_name}}/schedule.err
