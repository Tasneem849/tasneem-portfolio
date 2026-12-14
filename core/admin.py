from django.contrib import admin
from .models import AboutHighlight, ContactMessage, Education, Experience, Profile, SkillGroup

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'is_read', 'created_at')
    list_editable = ('is_read',)
    search_fields = ('name', 'email', 'message')
    
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "title", "public_email", "phone", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Site identity", {
            "fields": ("display_name", "brand_mark", "title"),
        }),
        ("Homepage introduction", {
            "fields": ("hero_greeting", "hero_headline", "hero_intro"),
        }),
        ("Contact and social links", {
            "fields": ("public_email", "phone", "location", "github_url", "linkedin_url"),
        }),
        ("About section", {
            "fields": ("about_eyebrow", "about_heading", "about_intro"),
        }),
        ("Skills section heading", {
            "fields": ("skills_eyebrow", "skills_heading"),
        }),
        ("Experience section heading", {
            "fields": ("experience_eyebrow", "experience_heading"),
        }),
        ("Profile photo and CVs", {
            "fields": ("photo", "cv", "qa_cv", "updated_at"),
        }),
    )
    def has_add_permission(self, request):
        return not Profile.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        # The Profile is a singleton site configuration record. Keep it editable,
        # but prevent deleting it through any Django Admin delete endpoint.
        return False


class OrderedContentAdmin(admin.ModelAdmin):
    list_editable = ("order",)
    ordering = ("order", "pk")


@admin.register(AboutHighlight)
class AboutHighlightAdmin(OrderedContentAdmin):
    list_display = ("title", "description", "order")
    search_fields = ("title", "description")


@admin.register(SkillGroup)
class SkillGroupAdmin(OrderedContentAdmin):
    list_display = ("title", "order")
    search_fields = ("title", "skills")


@admin.register(Experience)
class ExperienceAdmin(OrderedContentAdmin):
    list_display = ("role", "organization", "date_range", "order")
    search_fields = ("role", "organization", "description")


@admin.register(Education)
class EducationAdmin(OrderedContentAdmin):
    list_display = ("degree", "institution", "graduation_date", "order")
    search_fields = ("degree", "field_of_study", "institution")
