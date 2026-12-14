from django.contrib import admin
from .models import Project, ProjectImage, ProjectVideo


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1


class ProjectVideoInline(admin.TabularInline):
    model = ProjectVideo
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'featured', 'order', 'created_at')
    list_editable = ('status', 'featured', 'order')
    search_fields = ('title', 'tech_stack')
    list_filter = ('status', 'featured')
    prepopulated_fields = {"slug": ("title",)}
    inlines = [ProjectImageInline, ProjectVideoInline]
