from django import forms
from .models import CONTACT_MESSAGE_MAX_LENGTH, ContactMessage
import dns.exception
import dns.resolver

DISPOSABLE_DOMAINS = {
    "mailinator.com",
    "tempmail.com",
    "guerrillamail.com",
    "10minutemail.com",
    "yopmail.com",
}

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Please Write Your Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Please Write Your Email'}),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Happy to hear from you!',
                'maxlength': str(CONTACT_MESSAGE_MAX_LENGTH),
            }),
        }

    def clean_name(self):
        raw_name = self.data.get(self.add_prefix("name"), "")
        if isinstance(raw_name, str) and any(char in raw_name for char in "\r\n"):
            raise forms.ValidationError("Please enter your name on one line.")
        return self.cleaned_data["name"]
    
    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        domain = email.split("@")[-1]
        if domain in DISPOSABLE_DOMAINS:
            raise forms.ValidationError("Please use a permanent email address.")
        try:
            dns.resolver.resolve(domain, "MX")
        except (dns.exception.Timeout, dns.resolver.NoNameservers, dns.resolver.NoResolverConfiguration):
            # DNS infrastructure problems are temporary; don't block a real visitor.
            pass
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            raise forms.ValidationError(
                "This email domain cannot receive messages. Please check for typos."
            )
        except dns.exception.DNSException:
            raise forms.ValidationError(
                "This email domain cannot receive messages. Please check for typos."
            )

        return email
