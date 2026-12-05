# target=/etc/supervisor/conf.d/{{app_name}}/app.conf
# owner=root
# mode=644

[program:{{app_name}}_app]
directory={{app_dir}}
command={{app_dir}}/bin/service/app.sh
user={{user}}
autostart=true
autorestart=true
stdout_logfile={{log_dir}}/{{app_name}}/app.log
stderr_logfile={{log_dir}}/{{app_name}}/app.err
