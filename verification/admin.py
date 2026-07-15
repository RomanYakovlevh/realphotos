from django.contrib import admin

from .models import Verification


@admin.register(Verification)
class VerificationDataAdmin(admin.ModelAdmin):
    list_display = ('photo', 'verification_code', 'signature', 'location')
