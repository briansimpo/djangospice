from djangospice.queue import Queueable, ShouldQueue


class ${class_name}(Queueable, ShouldQueue):
    
    def handle(self):
        """Handle the job"""