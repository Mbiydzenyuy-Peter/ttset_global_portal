# TTSET GLOBAL LTD Staff Portal Demo Application

A complete **Flask staff registration and login system** customised for **TTSET GLOBAL LTD**.

## Included corrections

- Full TTSET GLOBAL LTD branding
- Updated shared layout and footer
- Homepage tagline added
- Services highlight cards added
- CTA strip added with Contact Us, Explore Services, and Access Staff Portal buttons
- Admin dashboard summary cards added
- Worker dashboard welcome panel added
- Worker dashboard quick tips and announcements added
- Improved CSS styling with TTSET-inspired colours

## Roles

- Admin
- Worker

## Demo accounts

- **Admin**
  - Username: `admin`
  - Password: `Admin@12345`

- **Worker**
  - Username: `worker`
  - Password: `Worker@12345`

## Project structure

```text
TTSET_GLOBAL_LTD_Staff_Portal/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── instance/
│   └── datasecure.db
├── static/
│   └── style.css
└── templates/
    ├── 404.html
    ├── admin_dashboard.html
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── worker_dashboard.html
    └── worker_profile.html
```

## Setup

1. Extract the zip.
2. Open a terminal in the project folder.
3. Create and activate a virtual environment.
4. Install requirements with `pip install -r requirements.txt`.
5. Copy `.env.example` to `.env`.
6. Run `python app.py`.
7. Open the local Flask URL in your browser.

## Note

The **latest registered user** on the admin dashboard is currently determined by the highest user ID in the database because the current schema does not include a registration timestamp.
