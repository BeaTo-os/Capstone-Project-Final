from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("records", "0002_requestrequirementcheck"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentrequest",
            name="awaiting_student_correction",
            field=models.BooleanField(
                default=False,
                help_text="True after Return for Corrections until the student resubmits.",
            ),
        ),
    ]
