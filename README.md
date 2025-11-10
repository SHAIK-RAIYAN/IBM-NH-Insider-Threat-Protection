# Insider Threat Predictive Risk Scoring Dashboard

A production-ready web application that leverages machine learning to assess and visualize employee risk scores for insider threat detection. The system uses a pre-trained Isolation Forest model to analyze user behavioral and psychometric data, providing administrators with actionable insights while maintaining employee privacy through role-based access controls.

## 🚀 Features

- **ML-Powered Risk Assessment**: Uses Isolation Forest anomaly detection with OCEAN personality traits and email behavior analysis
- **Dynamic Risk Adjustment**: Automatically increases risk scores for users with suspicious administrative access patterns
- **Database Seeding**: Automated generation of 50 realistic sample users for testing and demonstration
- **Enhanced Admin Dashboard**: Detailed activity metrics including email counts, attachments, and behavioral patterns
- **Database Administration Interface**: Full CRUD operations for user features with comprehensive access logging
- **Behavioral Monitoring**: Tracks and analyzes user access to sensitive administrative pages
- **Role-Based Access Control**: Secure admin and employee dashboards with appropriate data visibility
- **Real-Time Monitoring**: Daily risk score updates with automated threat detection and penalty application
- **Modern UI**: Built with React, TypeScript, and Shadcn/UI components
- **Enterprise Security**: JWT authentication, input validation, audit logging, and comprehensive error handling
- **Scalable Architecture**: FastAPI backend with Supabase PostgreSQL database

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Frontend │    │  FastAPI Backend │    │ Supabase Database│
│                 │    │                 │    │                 │
│ • Admin Dashboard│◄──►│ • Authentication│◄──►│ • Users         │
│ • Employee View │    │ • ML Pipeline   │    │ • Risk Scores   │
│ • DB Admin Page │    │ • CRUD APIs     │    │ • User Features │
│ • Landing Page  │    │ • Page Tracking │    │ • Page Visits   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │ Clerk Auth      │              │
         └──────────────►│ • Google SSO    │              │
                        │ • User Management│              │
                        └─────────────────┘              │
                                 │                       │
                        ┌─────────────────┐              │
                        │ ML Models       │              │
                        │ • Isolation Forest│◄────────────┘
                        │ • Standard Scaler│
                        │ • Risk Penalties│
                        └─────────────────┘
```

## 📋 Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **Supabase Account**
- **Clerk Account**
- **Git**

## 🛠️ Installation & Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd insider-threat-dashboard
```

### 2. Backend Setup

#### Install Python Dependencies

```bash
pip install -r requirements.txt
```

#### Environment Configuration

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-supabase-service-role-key

# Clerk Authentication
CLERK_SECRET_KEY=sk_test_your-clerk-secret-key
CLERK_WEBHOOK_SECRET=whsec_your-webhook-secret

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
ENVIRONMENT=development
DEBUG=true
```

### 3. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
```

Edit `frontend/.env.local`:

```env
VITE_CLERK_PUBLISHABLE_KEY=pk_test_your-clerk-publishable-key
VITE_API_URL=http://localhost:8000
VITE_ENVIRONMENT=development
```

### 4. Database Setup

#### Create Supabase Project

1. Go to [Supabase](https://supabase.com)
2. Create a new project
3. Note your project URL and API keys

#### Run Database Schema

```bash
# Connect to your Supabase database and run:
psql -h db.your-project.supabase.co -U postgres -d postgres -f schema.sql
```

Or use the Supabase SQL Editor to run the contents of `schema.sql`.

### 5. Clerk Authentication Setup

#### Create Clerk Application

1. Go to [Clerk Dashboard](https://dashboard.clerk.com)
2. Create a new application
3. Enable Google OAuth provider
4. Configure webhook endpoint: `https://your-domain.com/webhook/clerk`

#### Webhook Configuration

1. In Clerk Dashboard, go to Webhooks
2. Add endpoint: `https://your-api-domain.com/webhook/clerk`
3. Select events: `user.created`, `user.updated`, `user.deleted`
4. Copy the webhook secret to your `.env` file

### 6. ML Models Setup

Ensure you have the pre-trained models in the `models/` directory:

```
models/
├── if_model.joblib      # Isolation Forest model
└── scaler.joblib        # Standard Scaler
```

## 🚀 Running the Application

### Development Mode

#### Start Backend

```bash
# From project root
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

#### Start Frontend

```bash
# From frontend directory
cd frontend
npm run dev
```

#### Start Cron Jobs (Optional)

```bash
# From project root
python api/scheduler.py
```

### Production Mode

#### Using Docker Compose

```bash
# Copy environment files
cp .env.example .env
cp frontend/.env.example frontend/.env.local

# Edit environment files with production values
# Then start all services
docker-compose -f docker-compose.prod.yml up -d
```

## 📊 Data Management

### Database Seeding (Recommended for Testing)

For testing and demonstration purposes, use the automated database seeding script to generate 50 realistic sample users:

```bash
# Install Faker library (if not already installed)
pip install faker

# Run the seeding script
python seed_database.py

# Calculate initial risk scores for seeded users
python api/cron_job.py
```

The seeding script will:
- Generate 50 realistic employee profiles with names and emails
- Create corresponding user features with plausible OCEAN personality scores (15-50 range)
- Generate realistic email behavior data (email counts, attachments, sizes)
- Prevent accidental re-seeding by checking existing user count

### Manual Data Upload (Production)

1. Prepare your data files:
   - `psychometric.csv`: User personality traits (O, C, E, A, N columns)
   - `email.csv`: Email behavior data

2. Run the upload script:

```bash
python upload_data.py
```

3. Verify data upload:

```bash
python validate_upload.py
```

### Database Administration Interface

Access the DB Admin page at `/db-admin` to:
- View all user features in a comprehensive table
- Edit user behavioral data through modal forms
- Delete user feature records with confirmation dialogs
- Monitor all access through automatic logging

**Security Note**: All access to the DB Admin page is logged and monitored. Frequent access (>10 visits in 7 days) will automatically increase the user's risk score.

## 🛡️ Dynamic Risk Adjustment

The system includes intelligent behavioral monitoring that automatically adjusts risk scores based on user actions:

### Behavioral Monitoring
- **Page Visit Tracking**: All access to sensitive pages (especially `/db-admin`) is logged with timestamps
- **Pattern Analysis**: Daily cron job analyzes access patterns over the last 7 days
- **Threshold Detection**: Users exceeding the configured visit threshold trigger automatic risk penalties

### Risk Penalty System
- **Automatic Penalties**: Risk scores are increased by 5 points for users with suspicious access patterns
- **Threshold Configuration**: Default threshold is 10 visits to `/db-admin` in 7 days (configurable via `DB_ADMIN_VISIT_THRESHOLD`)
- **Score Capping**: Final risk scores are capped at the maximum value of 50
- **Enhanced Recommendations**: Users with penalties receive specific warnings about detected administrative access

### Configuration
```env
# Set the threshold for DB admin page visits before applying penalty
DB_ADMIN_VISIT_THRESHOLD=10
```

### Monitoring and Alerts
- All penalty applications are logged with detailed information
- System administrators receive alerts when penalties are applied
- Comprehensive audit trail maintains security compliance

## 🔧 Configuration

### Environment Variables

#### Backend (.env)

| Variable | Description | Required |
|----------|-------------|----------|
| `SUPABASE_URL` | Supabase project URL | Yes |
| `SUPABASE_KEY` | Supabase anon key | Yes |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key | Yes |
| `CLERK_SECRET_KEY` | Clerk secret key | Yes |
| `CLERK_WEBHOOK_SECRET` | Clerk webhook secret | Yes |
| `DB_ADMIN_VISIT_THRESHOLD` | DB admin page visit threshold for risk penalty (default: 10) | No |
| `API_HOST` | API host (default: 0.0.0.0) | No |
| `API_PORT` | API port (default: 8000) | No |
| `ENVIRONMENT` | Environment (development/production) | No |
| `DEBUG` | Debug mode (true/false) | No |

#### Frontend (.env.local)

| Variable | Description | Required |
|----------|-------------|----------|
| `VITE_CLERK_PUBLISHABLE_KEY` | Clerk publishable key | Yes |
| `VITE_API_URL` | Backend API URL | Yes |
| `VITE_ENVIRONMENT` | Environment | No |

### Admin User Configuration

The admin user is configured by email address. Update the email in:

1. Backend: `api/webhook_handler.py` (line with admin role assignment)
2. Frontend: `src/App.tsx` (admin badge display logic)

Default admin email: `shaikraiyan200@gmail.com`

## 🔒 Security Features

- **JWT Authentication**: Secure token-based authentication via Clerk
- **Role-Based Access Control**: Admin and employee role separation
- **Input Validation**: Comprehensive input sanitization and validation
- **Security Logging**: Audit trail for all sensitive operations
- **Error Handling**: Graceful error handling with user-friendly messages
- **CORS Protection**: Configurable CORS policies
- **SQL Injection Prevention**: Parameterized queries and ORM usage

## 📈 Monitoring & Logging

### Health Checks

- Backend: `GET /health`
- Frontend: `GET /health`
- Detailed health: `GET /api/health/detailed`

### Logging

Logs are structured and include:
- API access logs
- Authentication events
- Error tracking
- Security events
- ML pipeline execution logs

### Monitoring Endpoints

- `GET /api/monitoring/jobs` - Job execution history
- `GET /api/health/detailed` - System health status

## 🧪 Testing

### Backend Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest api/test_ml_pipeline.py

# Run with coverage
pytest --cov=api
```

### Frontend Tests

```bash
cd frontend
npm test
```

## 🚀 Deployment

### Docker Deployment

1. **Build and Deploy**:

```bash
# Production deployment
docker-compose -f docker-compose.prod.yml up -d
```

2. **Environment Setup**:
   - Copy `.env.example` to `.env`
   - Update all environment variables
   - Ensure SSL certificates are in place

3. **Database Migration**:
   - Run schema.sql on production database
   - Upload initial data using upload scripts

### Manual Deployment

#### Backend Deployment

```bash
# Install dependencies
pip install -r requirements.txt

# Run with Gunicorn
gunicorn api.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

#### Frontend Deployment

```bash
cd frontend
npm run build

# Serve with nginx or your preferred web server
# Copy dist/ contents to web server root
```

## 🔧 Troubleshooting

### Common Issues

1. **Database Connection Issues**:
   - Verify Supabase credentials
   - Check network connectivity
   - Ensure database schema is applied

2. **Authentication Problems**:
   - Verify Clerk configuration
   - Check webhook endpoint accessibility
   - Validate JWT tokens

3. **ML Pipeline Errors**:
   - Ensure model files exist in `models/` directory
   - Check data format and completeness
   - Verify feature column names match training data

4. **CORS Issues**:
   - Update `ALLOWED_ORIGINS` in backend configuration
   - Ensure frontend URL is whitelisted

### Debug Mode

Enable debug mode for detailed error messages:

```env
DEBUG=true
LOG_LEVEL=DEBUG
```

## 📚 API Documentation

### Authentication Endpoints

- `POST /webhook/clerk` - Clerk webhook handler

### Admin Endpoints

- `GET /api/all_users` - Get all users with risk scores and activity details
- `GET /api/user_detail/{user_id}` - Get detailed user information

### Employee Endpoints

- `GET /api/my_score` - Get current user's risk score

### Database Administration Endpoints (All Users)

- `POST /api/log_page_visit` - Log page visit for behavioral analysis
- `GET /api/db_admin/features` - Get all user features with pagination
- `PUT /api/db_admin/features/{feature_id}` - Update specific user feature record
- `DELETE /api/db_admin/features/{feature_id}` - Delete specific user feature record

### System Endpoints

- `GET /health` - Basic health check
- `GET /api/health/detailed` - Detailed system health
- `GET /api/monitoring/jobs` - Job execution history

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:

- **Technical Issues**: Create an issue in the repository
- **Security Concerns**: Email security@yourdomain.com
- **General Support**: Email support@yourdomain.com

## 🔄 Version History

- **v1.1.0** - Enhanced Features Release
  - Database seeding with 50 realistic sample users
  - Enhanced admin dashboard with detailed activity metrics
  - Database administration interface with CRUD operations
  - Dynamic risk adjustment based on administrative page access
  - Behavioral monitoring and access logging
  - Automated risk penalties for suspicious access patterns

- **v1.0.0** - Initial release with core functionality
  - ML-powered risk assessment
  - Admin and employee dashboards
  - Clerk authentication integration
  - Supabase database integration
  - Production-ready deployment configuration