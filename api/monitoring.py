"""
Monitoring and Error Handling for Batch Jobs

This module provides comprehensive monitoring, alerting, and error handling
for the daily risk score calculation batch jobs.
"""

import os
import json
import smtplib
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

from config import get_settings
from utils import setup_logger, get_current_timestamp
from supabase_client import get_supabase_client

logger = setup_logger(__name__)

class JobMonitor:
    """
    Monitors batch job execution and handles errors/alerts
    """
    
    def __init__(self):
        """Initialize the job monitor"""
        self.settings = get_settings()
        self.supabase_client = get_supabase_client()
        self.alerts_enabled = True
        
        # Monitoring thresholds
        self.max_execution_time = 3600  # 1 hour
        self.min_success_rate = 0.8  # 80%
        self.max_consecutive_failures = 3
        
        # Alert configuration
        self.alert_recipients = [
            "admin@dtaa.com",
            self.settings.ADMIN_EMAIL
        ]
    
    def log_job_execution(self, job_type: str, status: str, stats: Dict[str, Any]) -> bool:
        """
        Log job execution details to database
        
        Args:
            job_type: Type of job (e.g., 'risk_score_calculation')
            status: Job status ('success', 'failure', 'partial')
            stats: Job execution statistics
            
        Returns:
            True if logged successfully, False otherwise
        """
        try:
            log_entry = {
                'job_type': job_type,
                'status': status,
                'execution_time': stats.get('duration_seconds', 0),
                'users_processed': stats.get('users_processed', 0),
                'scores_updated': stats.get('scores_updated', 0),
                'errors_count': stats.get('errors', 0),
                'start_time': stats.get('start_time', get_current_timestamp()).isoformat(),
                'end_time': stats.get('end_time', get_current_timestamp()).isoformat(),
                'details': json.dumps(stats)
            }
            
            # Create job_logs table if it doesn't exist
            self._ensure_job_logs_table()
            
            # Insert log entry
            response = self.supabase_client.client.table('job_logs').insert(log_entry).execute()
            
            if response.data:
                logger.info(f"Job execution logged: {job_type} - {status}")
                return True
            else:
                logger.error("Failed to log job execution")
                return False
                
        except Exception as e:
            logger.error(f"Error logging job execution: {str(e)}")
            return False    

    def _ensure_job_logs_table(self) -> None:
        """Ensure job_logs table exists"""
        try:
            # Check if table exists by trying to select from it
            self.supabase_client.client.table('job_logs').select('id').limit(1).execute()
        except Exception:
            # Table doesn't exist, create it
            logger.info("Creating job_logs table...")
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS job_logs (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                job_type TEXT NOT NULL,
                status TEXT NOT NULL,
                execution_time FLOAT,
                users_processed INTEGER,
                scores_updated INTEGER,
                errors_count INTEGER,
                start_time TIMESTAMPTZ,
                end_time TIMESTAMPTZ,
                details JSONB,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_job_logs_job_type ON job_logs(job_type);
            CREATE INDEX IF NOT EXISTS idx_job_logs_status ON job_logs(status);
            CREATE INDEX IF NOT EXISTS idx_job_logs_start_time ON job_logs(start_time);
            """
            
            try:
                self.supabase_client.client.rpc('exec_sql', {'sql': create_table_sql}).execute()
                logger.info("Job logs table created successfully")
            except Exception as e:
                logger.warning(f"Could not create job_logs table: {str(e)}")
    
    def check_job_health(self, job_type: str = 'risk_score_calculation') -> Dict[str, Any]:
        """
        Check the health of recent job executions
        
        Args:
            job_type: Type of job to check
            
        Returns:
            Health status dictionary
        """
        try:
            logger.info(f"Checking health for job type: {job_type}")
            
            # Get recent job executions (last 7 days)
            cutoff_time = (get_current_timestamp() - timedelta(days=7)).isoformat()
            
            response = self.supabase_client.client.table('job_logs').select('*').eq(
                'job_type', job_type
            ).gte('start_time', cutoff_time).order('start_time', desc=True).execute()
            
            recent_jobs = response.data if response.data else []
            
            if not recent_jobs:
                return {
                    'status': 'unknown',
                    'message': 'No recent job executions found',
                    'recent_jobs_count': 0,
                    'success_rate': 0,
                    'avg_execution_time': 0,
                    'last_execution': None,
                    'consecutive_failures': 0
                }
            
            # Calculate health metrics
            total_jobs = len(recent_jobs)
            successful_jobs = len([j for j in recent_jobs if j['status'] == 'success'])
            success_rate = successful_jobs / total_jobs if total_jobs > 0 else 0
            
            # Calculate average execution time
            execution_times = [j['execution_time'] for j in recent_jobs if j['execution_time']]
            avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0
            
            # Check consecutive failures
            consecutive_failures = 0
            for job in recent_jobs:
                if job['status'] != 'success':
                    consecutive_failures += 1
                else:
                    break
            
            # Determine overall health status
            if consecutive_failures >= self.max_consecutive_failures:
                status = 'critical'
                message = f'{consecutive_failures} consecutive failures detected'
            elif success_rate < self.min_success_rate:
                status = 'warning'
                message = f'Success rate ({success_rate:.1%}) below threshold ({self.min_success_rate:.1%})'
            elif avg_execution_time > self.max_execution_time:
                status = 'warning'
                message = f'Average execution time ({avg_execution_time:.0f}s) exceeds threshold ({self.max_execution_time}s)'
            else:
                status = 'healthy'
                message = 'All metrics within normal ranges'
            
            return {
                'status': status,
                'message': message,
                'recent_jobs_count': total_jobs,
                'success_rate': success_rate,
                'avg_execution_time': avg_execution_time,
                'last_execution': recent_jobs[0]['start_time'] if recent_jobs else None,
                'consecutive_failures': consecutive_failures,
                'recent_jobs': recent_jobs[:5]  # Last 5 jobs for details
            }
            
        except Exception as e:
            logger.error(f"Error checking job health: {str(e)}")
            return {
                'status': 'error',
                'message': f'Health check failed: {str(e)}',
                'recent_jobs_count': 0,
                'success_rate': 0,
                'avg_execution_time': 0,
                'last_execution': None,
                'consecutive_failures': 0
            }  
  
    def send_alert(self, alert_type: str, message: str, details: Dict[str, Any] = None) -> bool:
        """
        Send alert notification
        
        Args:
            alert_type: Type of alert ('error', 'warning', 'info')
            message: Alert message
            details: Additional details dictionary
            
        Returns:
            True if alert sent successfully, False otherwise
        """
        try:
            if not self.alerts_enabled:
                logger.info("Alerts disabled, skipping alert notification")
                return True
            
            logger.info(f"Sending {alert_type} alert: {message}")
            
            # Log alert to database
            self._log_alert(alert_type, message, details)
            
            # Send email alert (if configured)
            email_sent = self._send_email_alert(alert_type, message, details)
            
            # Could add other alert methods here (Slack, webhook, etc.)
            
            return email_sent
            
        except Exception as e:
            logger.error(f"Error sending alert: {str(e)}")
            return False
    
    def _log_alert(self, alert_type: str, message: str, details: Dict[str, Any] = None) -> None:
        """Log alert to database"""
        try:
            alert_entry = {
                'alert_type': alert_type,
                'message': message,
                'details': json.dumps(details) if details else None,
                'created_at': get_current_timestamp().isoformat()
            }
            
            # Create alerts table if needed
            self._ensure_alerts_table()
            
            self.supabase_client.client.table('alerts').insert(alert_entry).execute()
            
        except Exception as e:
            logger.error(f"Error logging alert: {str(e)}")
    
    def _ensure_alerts_table(self) -> None:
        """Ensure alerts table exists"""
        try:
            self.supabase_client.client.table('alerts').select('id').limit(1).execute()
        except Exception:
            logger.info("Creating alerts table...")
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS alerts (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                details JSONB,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_alerts_type ON alerts(alert_type);
            CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts(created_at);
            """
            
            try:
                self.supabase_client.client.rpc('exec_sql', {'sql': create_table_sql}).execute()
                logger.info("Alerts table created successfully")
            except Exception as e:
                logger.warning(f"Could not create alerts table: {str(e)}")
    
    def _send_email_alert(self, alert_type: str, message: str, details: Dict[str, Any] = None) -> bool:
        """Send email alert (placeholder implementation)"""
        try:
            # This is a placeholder implementation
            # In production, you would configure SMTP settings and send actual emails
            
            logger.info(f"EMAIL ALERT [{alert_type.upper()}]: {message}")
            if details:
                logger.info(f"Alert details: {json.dumps(details, indent=2)}")
            
            # For now, just log the alert
            # In production, implement actual email sending:
            # - Configure SMTP server settings
            # - Create HTML email template
            # - Send to alert_recipients list
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending email alert: {str(e)}")
            return False
    
    def create_health_report(self) -> Dict[str, Any]:
        """
        Create comprehensive health report
        
        Returns:
            Health report dictionary
        """
        try:
            logger.info("Creating comprehensive health report...")
            
            # Check job health
            job_health = self.check_job_health()
            
            # Check database health
            db_health = self._check_database_health()
            
            # Check ML pipeline health
            ml_health = self._check_ml_pipeline_health()
            
            # Overall system health
            health_scores = []
            if job_health['status'] == 'healthy':
                health_scores.append(100)
            elif job_health['status'] == 'warning':
                health_scores.append(70)
            elif job_health['status'] == 'critical':
                health_scores.append(30)
            else:
                health_scores.append(0)
            
            if db_health['status'] == 'healthy':
                health_scores.append(100)
            else:
                health_scores.append(0)
            
            if ml_health['status'] == 'healthy':
                health_scores.append(100)
            else:
                health_scores.append(0)
            
            overall_score = sum(health_scores) / len(health_scores) if health_scores else 0
            
            if overall_score >= 90:
                overall_status = 'healthy'
            elif overall_score >= 70:
                overall_status = 'warning'
            else:
                overall_status = 'critical'
            
            return {
                'overall_status': overall_status,
                'overall_score': overall_score,
                'job_health': job_health,
                'database_health': db_health,
                'ml_pipeline_health': ml_health,
                'generated_at': get_current_timestamp().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error creating health report: {str(e)}")
            return {
                'overall_status': 'error',
                'overall_score': 0,
                'error': str(e),
                'generated_at': get_current_timestamp().isoformat()
            }    
    
    def _check_database_health(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            # Test database connection
            if not self.supabase_client.health_check():
                return {'status': 'unhealthy', 'message': 'Database connection failed'}
            
            # Check table counts
            users_response = self.supabase_client.client.table('users').select('id').execute()
            features_response = self.supabase_client.client.table('user_features').select('user_id').execute()
            scores_response = self.supabase_client.client.table('risk_scores').select('user_id').execute()
            
            users_count = len(users_response.data) if users_response.data else 0
            features_count = len(features_response.data) if features_response.data else 0
            scores_count = len(scores_response.data) if scores_response.data else 0
            
            return {
                'status': 'healthy',
                'message': 'Database connection successful',
                'users_count': users_count,
                'features_count': features_count,
                'scores_count': scores_count,
                'coverage_rate': (scores_count / users_count * 100) if users_count > 0 else 0
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'Database health check failed: {str(e)}'
            }

    def _check_ml_pipeline_health(self) -> Dict[str, Any]:
        """Check ML pipeline health"""
        try:
            from ml_pipeline import get_ml_pipeline
            
            # Check if ML pipeline is initialized
            ml_pipeline = get_ml_pipeline()
            if ml_pipeline is None:
                return {'status': 'unhealthy', 'message': 'ML pipeline not initialized'}
            
            # Check if models are loaded
            if ml_pipeline.isolation_forest_model is None or ml_pipeline.standard_scaler is None:
                return {'status': 'unhealthy', 'message': 'ML models not loaded'}
            
            return {
                'status': 'healthy',
                'message': 'ML pipeline operational',
                'models_loaded': True
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'ML pipeline health check failed: {str(e)}'
            }

class RetryHandler:
    """
    Handles retry logic for failed operations
    """
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        """
        Initialize retry handler
        
        Args:
            max_retries: Maximum number of retry attempts
            base_delay: Base delay between retries (exponential backoff)
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.logger = setup_logger(__name__)
    
    def retry_with_backoff(self, func, *args, **kwargs):
        """
        Execute function with exponential backoff retry
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result or raises last exception
        """
        import time
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                
                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)  # Exponential backoff
                    self.logger.warning(f"Attempt {attempt + 1} failed: {str(e)}. Retrying in {delay}s...")
                    time.sleep(delay)
                else:
                    self.logger.error(f"All {self.max_retries + 1} attempts failed. Last error: {str(e)}")
        
        raise last_exception

# Global monitor instance
_monitor: Optional[JobMonitor] = None

def get_monitor() -> JobMonitor:
    """Get the global job monitor instance"""
    global _monitor
    if _monitor is None:
        _monitor = JobMonitor()
    return _monitor

def get_retry_handler() -> RetryHandler:
    """Get a new retry handler instance"""
    return RetryHandler()