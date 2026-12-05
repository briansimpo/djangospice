# target=/etc/supervisor/conf.d/{{app_name}}/queue.conf
# owner=root
# mode=644

[program:{{app_name}}_queue]
directory={{app_dir}}
command={{app_dir}}/bin/service/queue.sh
user={{user}}
autostart=true
autorestart=true
stdout_logfile={{log_dir}}/{{app_name}}/queue.log
stderr_logfile={{log_dir}}/{{app_name}}/queue.err
