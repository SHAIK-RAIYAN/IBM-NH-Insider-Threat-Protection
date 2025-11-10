"""
Scheduler for Daily Risk Score Calculation

This script provides scheduling functionality for the daily cron job.
It can run the job immediately, schedule it for daily execution, or run
it at specified intervals for testing.
"""

import sys
import time
import schedule
import threading
from pathlib import Path
from datetime import datetime, timezone
import argparse

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from config import get_settings
from utils import setup_logger
from cron_job import RiskScoreCronJob
from ml_pipeline import initialize_ml_pipeline

logger = setup_logger(__name__)

class RiskScoreScheduler:
    """
    Scheduler for risk score calculation jobs
    """
    
    def __init__(self):
        """Initialize the scheduler"""
        self.settings = get_settings()
        self.is_running = False
        self.last_run_time = None
        self.last_run_success = None
        
        # Initialize ML pipeline once
        try:
            logger.info("Initializing ML pipeline for scheduler...")
            initialize_ml_pipeline()
            logger.info("ML pipeline initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ML pipeline: {str(e)}")
            raise
    
    def run_job(self) -> bool:
        """
        Run the risk score calculation job
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Starting scheduled risk score calculation...")
            start_time = datetime.now(timezone.utc)
            
            # Create and run cron job
            cron_job = RiskScoreCronJob()
            success = cron_job.run()
            
            # Update tracking variables
            self.last_run_time = start_time
            self.last_run_success = success
            
            if success:
                logger.info("Scheduled risk score calculation completed successfully")
            else:
                logger.error("Scheduled risk score calculation failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Error in scheduled job execution: {str(e)}")
            self.last_run_success = False
            return False
    
    def schedule_daily(self, time_str: str = "02:00") -> None:
        """
        Schedule the job to run daily at specified time
        
        Args:
            time_str: Time in HH:MM format (24-hour)
        """
        try:
            logger.info(f"Scheduling daily risk score calculation at {time_str}")
            
            # Clear any existing schedules
            schedule.clear()
            
            # Schedule daily job
            schedule.every().day.at(time_str).do(self.run_job)
            
            logger.info(f"Daily schedule set for {time_str}")
            
        except Exception as e:
            logger.error(f"Error scheduling daily job: {str(e)}")
            raise
    
    def schedule_interval(self, minutes: int) -> None:
        """
        Schedule the job to run at specified intervals (for testing)
        
        Args:
            minutes: Interval in minutes
        """
        try:
            logger.info(f"Scheduling risk score calculation every {minutes} minutes")
            
            # Clear any existing schedules
            schedule.clear()
            
            # Schedule interval job
            schedule.every(minutes).minutes.do(self.run_job)
            
            logger.info(f"Interval schedule set for every {minutes} minutes")
            
        except Exception as e:
            logger.error(f"Error scheduling interval job: {str(e)}")
            raise
    
    def start_scheduler(self) -> None:
        """
        Start the scheduler in a background thread
        """
        try:
            if self.is_running:
                logger.warning("Scheduler is already running")
                return
            
            logger.info("Starting risk score scheduler...")
            self.is_running = True
            
            def run_scheduler():
                """Background scheduler loop"""
                while self.is_running:
                    try:
                        schedule.run_pending()
                        time.sleep(60)  # Check every minute
                    except Exception as e:
                        logger.error(f"Error in scheduler loop: {str(e)}")
                        time.sleep(60)  # Continue after error
            
            # Start scheduler in background thread
            scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
            scheduler_thread.start()
            
            logger.info("Risk score scheduler started successfully")
            
        except Exception as e:
            logger.error(f"Error starting scheduler: {str(e)}")
            self.is_running = False
            raise
    
    def stop_scheduler(self) -> None:
        """Stop the scheduler"""
        logger.info("Stopping risk score scheduler...")
        self.is_running = False
        schedule.clear()
        logger.info("Risk score scheduler stopped")
    
    def get_status(self) -> dict:
        """
        Get scheduler status information
        
        Returns:
            Status dictionary
        """
        next_run = None
        if schedule.jobs:
            next_run = schedule.next_run()
        
        return {
            'is_running': self.is_running,
            'scheduled_jobs': len(schedule.jobs),
            'next_run': next_run.isoformat() if next_run else None,
            'last_run_time': self.last_run_time.isoformat() if self.last_run_time else None,
            'last_run_success': self.last_run_success
        }
    
    def run_interactive(self) -> None:
        """
        Run scheduler in interactive mode with status updates
        """
        try:
            logger.info("Starting interactive scheduler mode...")
            print("Risk Score Scheduler - Interactive Mode")
            print("=" * 40)
            
            # Display current status
            status = self.get_status()
            print(f"Scheduler running: {status['is_running']}")
            print(f"Scheduled jobs: {status['scheduled_jobs']}")
            print(f"Next run: {status['next_run'] or 'Not scheduled'}")
            print(f"Last run: {status['last_run_time'] or 'Never'}")
            print(f"Last run success: {status['last_run_success']}")
            print()
            
            if not self.is_running:
                print("Scheduler is not running. Use --start to begin scheduling.")
                return
            
            print("Scheduler is running. Press Ctrl+C to stop.")
            print("Status updates every 5 minutes...")
            print()
            
            # Status update loop
            while self.is_running:
                try:
                    time.sleep(300)  # 5 minutes
                    
                    status = self.get_status()
                    current_time = datetime.now(timezone.utc)
                    
                    print(f"[{current_time.strftime('%Y-%m-%d %H:%M:%S')}] Status Update:")
                    print(f"  Next run: {status['next_run'] or 'Not scheduled'}")
                    print(f"  Last run: {status['last_run_time'] or 'Never'}")
                    print(f"  Last success: {status['last_run_success']}")
                    print()
                    
                except KeyboardInterrupt:
                    print("\nReceived interrupt signal. Stopping scheduler...")
                    break
                except Exception as e:
                    logger.error(f"Error in interactive mode: {str(e)}")
                    time.sleep(60)
            
            self.stop_scheduler()
            print("Scheduler stopped.")
            
        except Exception as e:
            logger.error(f"Error in interactive mode: {str(e)}")
            self.stop_scheduler()

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Risk Score Calculation Scheduler")
    parser.add_argument("--run-now", action="store_true", help="Run the job immediately")
    parser.add_argument("--daily", metavar="TIME", help="Schedule daily at specified time (HH:MM)")
    parser.add_argument("--interval", type=int, metavar="MINUTES", help="Schedule at interval (minutes)")
    parser.add_argument("--start", action="store_true", help="Start the scheduler")
    parser.add_argument("--interactive", action="store_true", help="Run in interactive mode")
    parser.add_argument("--status", action="store_true", help="Show scheduler status")
    
    args = parser.parse_args()
    
    print("Insider Threat Dashboard - Risk Score Scheduler")
    print("=" * 50)
    
    try:
        # Create scheduler
        scheduler = RiskScoreScheduler()
        
        if args.run_now:
            # Run job immediately
            print("Running risk score calculation immediately...")
            success = scheduler.run_job()
            if success:
                print("✅ Job completed successfully!")
            else:
                print("❌ Job failed!")
            return success
        
        elif args.daily:
            # Schedule daily
            scheduler.schedule_daily(args.daily)
            print(f"Scheduled daily execution at {args.daily}")
            
            if args.start:
                scheduler.start_scheduler()
                if args.interactive:
                    scheduler.run_interactive()
                else:
                    print("Scheduler started. Run with --interactive for status updates.")
        
        elif args.interval:
            # Schedule at intervals
            scheduler.schedule_interval(args.interval)
            print(f"Scheduled execution every {args.interval} minutes")
            
            if args.start:
                scheduler.start_scheduler()
                if args.interactive:
                    scheduler.run_interactive()
                else:
                    print("Scheduler started. Run with --interactive for status updates.")
        
        elif args.status:
            # Show status
            status = scheduler.get_status()
            print("Scheduler Status:")
            print(f"  Running: {status['is_running']}")
            print(f"  Scheduled jobs: {status['scheduled_jobs']}")
            print(f"  Next run: {status['next_run'] or 'Not scheduled'}")
            print(f"  Last run: {status['last_run_time'] or 'Never'}")
            print(f"  Last success: {status['last_run_success']}")
        
        else:
            # Show help
            parser.print_help()
            print("\nExamples:")
            print("  python scheduler.py --run-now")
            print("  python scheduler.py --daily 02:00 --start --interactive")
            print("  python scheduler.py --interval 60 --start")
            print("  python scheduler.py --status")
        
        return True
        
    except Exception as e:
        logger.error(f"Scheduler error: {str(e)}")
        print(f"\n💥 Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)