import factory
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f'user{n}@example.com')
    username = factory.Sequence(lambda n: f'user{n}')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    role = 'ATHLETE'
    is_verified = True
    is_active = True


class AdminFactory(UserFactory):
    role = 'ADMIN'
    email = factory.Sequence(lambda n: f'admin{n}@example.com')


class OrganizerFactory(UserFactory):
    role = 'ORGANIZER'
    email = factory.Sequence(lambda n: f'organizer{n}@example.com')


class ProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'users.Profile'

    user = factory.SubFactory(UserFactory)
    city = 'Test City'
    country = 'Test Country'


class SportFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'sports.Sport'

    name = factory.Sequence(lambda n: f'Sport {n}')
    description = 'Test sport description'
    category = 'BOTH'
    is_active = True


class VenueFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'venues.Venue'

    name = factory.Sequence(lambda n: f'Venue {n}')
    address = '123 Test Street'
    city = 'Test City'
    country = 'Test Country'
    capacity = 1000
    description = 'Test venue'
    created_by = factory.SubFactory(UserFactory)
    is_active = True


class EventFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'events.Event'

    name = factory.Sequence(lambda n: f'Event {n}')
    sport = factory.SubFactory(SportFactory)
    organizer = factory.SubFactory(OrganizerFactory)
    venue = factory.SubFactory(VenueFactory)
    description = 'Test event'
    start_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    end_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=31))
    registration_start = factory.LazyFunction(lambda: timezone.now() - timedelta(days=7))
    registration_end = factory.LazyFunction(lambda: timezone.now() + timedelta(days=20))
    status = 'REGISTRATION_OPEN'
    max_participants = 100
    entry_fee = 50.00
    is_public = True


class CategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'events.Category'

    name = factory.Sequence(lambda n: f'Category {n}')
    sport = factory.SubFactory(SportFactory)
    age_min = 18
    age_max = 35
    gender = 'BOTH'
    is_active = True


class TeamFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'teams.Team'

    name = factory.Sequence(lambda n: f'Team {n}')
    sport = factory.SubFactory(SportFactory)
    coach = factory.SubFactory(UserFactory)
    description = 'Test team'
    created_by = factory.SubFactory(UserFactory)
    is_active = True


class TeamMemberFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'teams.TeamMember'

    team = factory.SubFactory(TeamFactory)
    user = factory.SubFactory(UserFactory)
    role = 'PLAYER'
    is_active = True


class RegistrationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'registrations.Registration'

    event = factory.SubFactory(EventFactory)
    user = factory.SubFactory(UserFactory)
    status = 'PENDING'
    payment_status = 'UNPAID'


class MatchFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'matches.Match'

    event = factory.SubFactory(EventFactory)
    team_a = factory.SubFactory(TeamFactory)
    team_b = factory.SubFactory(TeamFactory)
    scheduled_time = factory.LazyFunction(lambda: timezone.now() + timedelta(days=35))
    round_number = 1
    match_type = 'SINGLE'
    status = 'SCHEDULED'


class BracketFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'matches.Bracket'

    event = factory.SubFactory(EventFactory)
    category = factory.SubFactory(CategoryFactory)
    type = 'SINGLE_ELIMINATION'
    config = {}


class ResultFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'results.Result'

    match = factory.SubFactory(MatchFactory, status='COMPLETED')
    score_a = '3'
    score_b = '1'
    is_verified = False


class NotificationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'notifications.Notification'

    user = factory.SubFactory(UserFactory)
    type = 'GENERAL'
    title = 'Test Notification'
    message = 'This is a test notification.'
    is_read = False


class PaymentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'payments.Payment'

    registration = factory.SubFactory(RegistrationFactory)
    amount = 50.00
    currency = 'USD'
    method = 'STRIPE'
    status = 'PENDING'
