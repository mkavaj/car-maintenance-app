from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from .models import Car, ServiceRecord
from .forms import CarForm, ServiceRecordForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.decorators import login_required
from datetime import date
import logging
from django.contrib import messages
logger = logging.getLogger(__name__)

@login_required
def car_list(request):
    cars = Car.objects.filter(user=request.user)
    all_notifications = []
    today = date.today()

    # Read ephemeral notifications stored in session (set when adding a service)
    raw_session_notes = request.session.get('ephemeral_notifications', []) if request.session.get('ephemeral_notifications') else []
    # Remove any legacy internal 'Needs oil change based on service history' messages to avoid duplicates
    session_notes = [sn for sn in raw_session_notes if 'Needs oil change based on service history' not in (sn.get('message') or '')]
    if len(session_notes) != len(raw_session_notes):
        # persist cleaned list back to session
        request.session['ephemeral_notifications'] = session_notes
        request.session.modified = True

    for car in cars:
        car_notes = []

        # Determine a sensible current mileage using latest service or car.mileage
        latest_service = car.services.order_by('-date', '-id').first()
        if latest_service:
            current_mileage = max(car.mileage or 0, latest_service.mileage or 0)
        else:
            current_mileage = car.mileage or 0

        # Last oil service (by mileage then date)
        last_oil = car.services.filter(service_type='oil').order_by('-mileage', '-date').first()
        if last_oil:
            last_oil_mileage = last_oil.mileage or 0
            car.oil_change_count = car.services.filter(service_type='oil').count()
            # If more than 20_000 km since last oil change => notify
            if current_mileage - last_oil_mileage >= 20000:
                car_notes.append(f"Your car has driven {current_mileage - last_oil_mileage:,} km since the last oil change (at {last_oil_mileage:,} km). Time to change the oil!")
        else:
            car.oil_change_count = 0
            if current_mileage >= 20000:
                car_notes.append("Your car has passed 20,000 km and hasn't had an oil change. Time to change the oil!")

        # Tire notifications based on last tire service history
        last_tire = car.services.filter(service_type='tire').order_by('-date').first()
        tire_type = None
        if last_tire and last_tire.tire_type:
            tire_type = last_tire.tire_type
        else:
            tire_type = car.current_tire_type or 'none'

        # November -> suggest winter/all-season
        if today.month == 11 and today.day >= 1:
            if tire_type not in ['winter', 'allseason']:
                car_notes.append("It's November! Change to winter or all-season tires.")
        # March -> suggest removing winter tires
        if today.month == 3 and today.day >= 1:
            if tire_type == 'winter':
                car_notes.append("It's March! Remove your winter tires.")

        # Attach notes to car and aggregate for toasts
        for note in car_notes:
            all_notifications.append({'car': car, 'message': note})
        car.notifications = car_notes

    # Add session ephemeral notifications (created at service creation time)
    for sn in session_notes:
        try:
            car = cars.get(id=sn.get('car_id'))
            all_notifications.append({'car': car, 'message': sn.get('message')})
        except Car.DoesNotExist:
            # ignore
            pass

    return render(request, "cars.html", {"cars": cars, "all_notifications": all_notifications})


def home(request):
    return render(request, 'home.html')


@login_required
def add_car(request):
    if request.method == 'POST':
        form = CarForm(request.POST, request.FILES)
        if form.is_valid():
            car = form.save(commit=False)
            car.user = request.user
            car.save()
            return redirect('car_list')
    else:
        form = CarForm()
    return render(request, 'add_cars.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return render(request, 'logout.html')


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})


@login_required
def car_detail(request, car_id):
    car = get_object_or_404(Car, id=car_id, user=request.user)
    service_form = ServiceRecordForm()
    services = car.services.order_by('-date')
    # Pass ephemeral notifications from session so they can be shown on this page immediately
    raw_session_notes = request.session.get('ephemeral_notifications', []) if request.session.get('ephemeral_notifications') else []
    # Remove any legacy internal 'Needs oil change based on service history' messages to avoid duplicates
    session_notes = [sn for sn in raw_session_notes if 'Needs oil change based on service history' not in (sn.get('message') or '')]
    if len(session_notes) != len(raw_session_notes):
        request.session['ephemeral_notifications'] = session_notes
        request.session.modified = True
    session_notifications = []
    for sn in session_notes:
        try:
            note_car = Car.objects.get(id=sn.get('car_id'), user=request.user)
            session_notifications.append({'car': note_car, 'message': sn.get('message')})
        except Car.DoesNotExist:
            continue

    return render(request, "car_detail.html", {"car": car, "services": services, "service_form": service_form, "session_notifications": session_notifications})


@login_required
def add_service_record(request, car_id):
    car = get_object_or_404(Car, id=car_id, user=request.user)
    if request.method != 'POST':
        return redirect('car_detail', car_id=car.id)

    form = ServiceRecordForm(request.POST)
    if not form.is_valid():
        return redirect('car_detail', car_id=car.id)

    service = form.save(commit=False)
    service.car = car
    # If 'other' is selected, ensure custom_service_name is set
    if service.service_type == 'other' and not service.custom_service_name:
        service.custom_service_name = request.POST.get('custom_service_name', '')
    service.save()

    # Update car's mileage if the service reports a higher mileage
    try:
        if service.mileage and (car.mileage is None or service.mileage > car.mileage):
            car.mileage = service.mileage
    except Exception:
        pass

    # If a tire service was recorded, update current_tire_type on the car
    if service.service_type == 'tire' and service.tire_type:
        car.current_tire_type = service.tire_type

    car.save()

    # Ephemeral notification: if an oil change was logged in December while on summer tires, notify user
    if service.service_type == 'oil':
        check_date = getattr(service, 'date', None) or date.today()
        # Treat November through February as the winter-changing window so logging an oil
        # change during this period while on summer tires triggers a reminder to switch.
        if getattr(check_date, 'month', None) in (11, 12, 1, 2):
            # gather candidate tire types from multiple reliable sources
            candidates = []
            if getattr(service, 'tire_type', None):
                candidates.append(service.tire_type)
            last_tire_before = ServiceRecord.objects.filter(car=car, service_type='tire', date__lte=check_date).order_by('-date', '-id').first()
            if last_tire_before and getattr(last_tire_before, 'tire_type', None):
                candidates.append(last_tire_before.tire_type)
            if car.current_tire_type:
                candidates.append(car.current_tire_type)
            last_tire_any = ServiceRecord.objects.filter(car=car, service_type='tire').order_by('-date', '-id').first()
            if last_tire_any and getattr(last_tire_any, 'tire_type', None):
                candidates.append(last_tire_any.tire_type)

            # normalize and check; avoid duplicate identical messages in session
            msg = 'You recorded a service during the winter window while the car has summer tires — consider switching to winter or all-season tires.'
            sess = request.session.setdefault('ephemeral_notifications', [])
            # normalize candidate values to plain lowercase strings for robust matching
            norm_candidates = [str(t).strip().lower() for t in candidates if t is not None]
            # Accept both exact 'summer' and display-like 'summer tires' variants
            found = any('summer' == c or c.startswith('summer') for c in norm_candidates)
            logger.debug('Winter notification check for car %s on %s — candidates=%s found=%s', car.id, check_date, norm_candidates, found)
            if found and not any(sn.get('message') == msg and sn.get('car_id') == car.id for sn in sess):
                logger.info('Appending winter-tire reminder for car %s (candidates=%s)', car.id, norm_candidates)
                sess.append({'car_id': car.id, 'message': msg})
                request.session.modified = True
                # Also add a Django one-time message so it reliably appears immediately
                try:
                    messages.info(request, msg)
                except Exception:
                    logger.exception('Failed to add Django message for car %s', car.id)

            elif not found:
                logger.debug('No summer tire candidate found for car %s — candidates=%s', car.id, norm_candidates)

    return redirect('car_detail', car_id=car.id)
