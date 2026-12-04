# MediTrack AI – Smart Medicine Availability & Pharmacy Finder

## 📌 Project Overview

MediTrack AI is a web-based application designed to help users search for medicines and find pharmacies based on medicine availability, price, quantity, and location.

The system provides a centralized platform where users can search medicines, explore pharmacy inventory, and view availability information through an interactive interface.

## 🎯 Objectives

- Search for medicines by name.
- Find pharmacies based on medicine availability.
- Display medicine prices and stock quantities.
- Allow pharmacy owners to manage medicine inventory.
- Provide an interactive pharmacy finder with map integration.
- Display dashboard statistics and visualizations.
- Maintain user accounts and medicine search history.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| Flask-SQLAlchemy | Database management |
| PostgreSQL | Database |
| Supabase | Cloud database hosting |
| HTML5 | Frontend structure |
| CSS3 | Styling |
| JavaScript | Frontend functionality |
| Bootstrap (if used) | UI components |
| Leaflet.js | Interactive maps |
| OpenStreetMap | Map data |
| Chart.js | Dashboard charts |

## ✨ Features

### 1. User Authentication
- User registration
- Secure password hashing
- Login and logout

### 2. Medicine Search
- Search medicines by name.
- View available medicine information.
- Check stock availability.

### 3. Pharmacy Finder
- Explore pharmacy locations on an interactive map.
- Filter pharmacies based on medicine availability.
- Sort results by price, stock quantity, and distance.

### 4. Pharmacy Inventory Management
- Add medicines.
- Update stock quantities.
- Edit medicine prices.
- Delete inventory records.

### 5. Dashboard
- View medicine stock statistics.
- Compare pharmacy-wise stock.
- Visualize recent medicine searches.

### 6. Search History
- Maintain user medicine search records.
- Display recent searches.

## 📁 Project Structure

```text
MediTrack-AI/
│
├── app.py
├── requirements.txt
├── .env
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── register.html
│   ├── login.html
│   ├── dashboard.html
│   ├── pharmacy.html
│   ├── edit_inventory.html
│   ├── pharmacy_finder.html
│   └── pharmacy_detail.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   └── images/
│
└── venv/
```

## ⚙️ Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/MediTrack-AI.git
```

### Step 2: Navigate to the Project Folder

```bash
cd MediTrack-AI
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure Environment Variables

Create a `.env` file in the project root directory.

Add:

```env
SECRET_KEY=your_secret_key
DATABASE_URL=your_supabase_database_url
```

Replace the example values with your own credentials. Never upload the `.env` file to GitHub.

### Step 7: Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## 🗄️ Database

The application uses PostgreSQL hosted through Supabase.

The database includes the following main tables:

- User
- Medicine
- Pharmacy
- Stock
- SearchHistory

## 🔐 Security

- Passwords are stored using secure password hashing.
- Environment variables are used for sensitive configuration.
- Database credentials are not included in the public source code.

## ⚠️ Disclaimer

This project is an academic demonstration. Pharmacy locations, medicine inventory, prices, and availability may contain sample data and are not guaranteed to reflect real-time pharmacy information.

Users should confirm availability and prices directly with pharmacies. MediTrack AI does not provide medical diagnosis or treatment recommendations.

## 🚀 Future Enhancements

- Real-time pharmacy inventory integration.
- Medicine availability notifications.
- Improved location-based pharmacy recommendations.
- Mobile-friendly application interface.
- Advanced analytics and reporting.

## 👨‍💻 Project Information

**Project Name:** MediTrack AI – Smart Medicine Availability & Pharmacy Finder

**Domain:** Artificial Intelligence / Healthcare Technology

**Application Type:** Web-Based Application

**Backend:** Python Flask

**Database:** PostgreSQL (Supabase)

---

*Developed as an academic project.*

:::
