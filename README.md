# Car Service Manager (PitStop)
A Django web application to manage cars and their service records.  
Users can create accounts, maintain a personal garage, upload car photos, and log service history (oil changes, tire swaps, inspections, and custom services). The app provides contextual reminders (e.g., oil-change mileage warnings, seasonal tire suggestions) and a responsive Bootstrap UI.

## Key features
- Multi-account authentication — each user has a private garage and can only view/manage their own cars.
- Add cars with make, model, year, mileage and an optional photo.
- Add service records per car: date, mileage, service type (predefined), optional custom service name, tire type, and notes.
- Service history table per car.
- Smart notifications:
  - Oil change reminder after 20,000 km since last oil change.
  - Seasonal tire reminders (November → switch to winter/all-season; March → remove winter tires).
  - Session-based toasts for immediate feedback after adding a service.
- Responsive layout built with Bootstrap 5.
- Simple client-side JS to show the "custom service" field only when required.

## Tech stack
- Backend: Django (Python)
- Database: SQLite (development; easy to switch to PostgreSQL/MySQL)
- Frontend: Django templates + Bootstrap 5 + vanilla JavaScript
- Image handling: Pillow (for `ImageField`)

