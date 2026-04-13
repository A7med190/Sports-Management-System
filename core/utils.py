from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils.text import slugify
import random
import string


def send_email(to_email, subject, template_name, context=None):
    if context is None:
        context = {}
    html_content = render_to_string(f'emails/{template_name}.html', context)
    text_content = strip_tags(html_content)
    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email],
    )
    email.attach_alternative(html_content, 'text/html')
    email.send()


def generate_unique_slug(model_class, base_slug, field_name='slug', max_length=50):
    slug = slugify(base_slug)[:max_length]
    unique_slug = slug
    counter = 1
    while model_class.objects.filter(**{field_name: unique_slug}).exists():
        suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
        unique_slug = f"{slug[:max_length-len(suffix)-1]}-{suffix}"
        counter += 1
        if counter > 100:
            break
    return unique_slug
