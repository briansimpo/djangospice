from djangospice.package import AppConfig

class QueuesConfig(AppConfig):
    name = "djangospice.queues"


namespace = QueuesConfig.namespace