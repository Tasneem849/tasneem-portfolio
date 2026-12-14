import logging

from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMessage
from django_ratelimit.core import is_ratelimited
from projects.models import Project
from .forms import ContactForm
from .models import AboutHighlight, Education, Experience, Profile, SkillGroup

logger = logging.getLogger(__name__)

def index(request):
    projects = Project.objects.filter(featured=True).prefetch_related("images", "videos")
    page_content = {
        "projects": projects,
        "about_highlights": AboutHighlight.objects.all(),
        "skill_groups": SkillGroup.objects.all(),
        "experiences": Experience.objects.all(),
        "education_entries": Education.objects.all(),
    }
    if request.method == 'POST':
        if request.POST.get('website'):
            return redirect('index')
        form = ContactForm(request.POST)
        if form.is_valid():
            # Count only valid submissions, so visitors can correct typos
            # without using up their message allowance.
            if is_ratelimited(
                request,
                group="core.contact_form",
                key="ip",
                rate=settings.CONTACT_FORM_RATE_LIMIT,
                method="POST",
                increment=True,
            ):
                logger.info("Contact form rate limit reached")
                messages.error(
                    request,
                    "You have sent several messages recently. Please try again later.",
                )
                return render(
                    request,
                    'index.html',
                    {**page_content, "form": form},
                    status=429,
                )

            contact = form.save()
            profile = Profile.objects.first()
            notification_recipient = (
                profile.public_email if profile else settings.DEFAULT_FROM_EMAIL
            )
            try:
                EmailMessage(
                    subject=f"New Portfolio Message from {contact.name}",
                    body=f"From: {contact.name} <{contact.email}>\n\n{contact.message}",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[notification_recipient],
                    reply_to=[contact.email],
                ).send(using="default")
            except Exception:
                logger.exception(
                    "Could not send email notification for contact message id=%s",
                    contact.pk,
                )
            messages.success(request, "Thank you! Your message has been received.")
            return redirect('index')
    else:
        form = ContactForm()
    
    return render(request, 'index.html', {**page_content, "form": form})
