from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.sports.models import Sport
from apps.venues.models import Venue
from apps.events.models import Event, EventCategory
from apps.teams.models import Team
from faker import Faker
import random

User = get_user_model()
fake = Faker()


class Command(BaseCommand):
    help = 'Seed database with sample data'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding Sports Management database...')

        # Create admin
        if not User.objects.filter(email='admin@sports.com').exists():
            User.objects.create_superuser(
                email='admin@sports.com',
                password='admin123',
                first_name='Admin',
                last_name='User'
            )

        # Create test users
        roles = ['athlete', 'coach', 'organizer', 'spectator']
        for i in range(10):
            email = f'user{i+1}@example.com'
            if not User.objects.filter(email=email).exists():
                User.objects.create_user(
                    email=email,
                    password='password123',
                    first_name=fake.first_name(),
                    last_name=fake.last_name()
                )

        # Create sports
        sports = ['Football', 'Basketball', 'Tennis', 'Swimming', 'Athletics', 'Cricket', 'Volleyball']
        for sport in sports:
            Sport.objects.get_or_create(name=sport)

        # Create venues
        for i in range(5):
            Venue.objects.get_or_create(
                name=f'{fake.city()} Stadium',
                defaults={
                    'address': fake.address(),
                    'capacity': random.randint(1000, 50000),
                    'city': fake.city(),
                    'country': fake.country()
                }
            )

        # Create categories
        categories = ['Tournament', 'League', 'Friendly', 'Championship']
        for cat in categories:
            EventCategory.objects.get_or_create(name=cat)

        self.stdout.write(self.style.SUCCESS('Successfully seeded Sports database!'))