from djangospice.forms import DynamicModelForm
$model_import


class ${class_name}(DynamicModelForm):

    class Meta:
        model = ${model_class}
        fields = "__all__"