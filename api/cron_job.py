"""
Daily Cron Job for Risk Score Calculation

This script runs daily to calculate risk scores for all users in the system.
It fetches user features, processes them through the ML pipeline, and updates
the risk_scores table with new scores and recommendations.
"""

import sys
import os
import asyncio
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Any

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from config import get_settings
from utils import setup_logger, get_current_timestamp, batch_process_dataframe
from supabase_client import get_supabase_client
from ml_pipeline import initialize_ml_pipeline, calculate_risk_scores, get_recommendations, get_ml_pipeline
from monitoring import get_monitor, get_retry_handler

logger = setup_logger(__name__)

class RiskScoreCronJob:
    """
    Daily cron job for calculating and updating risk scores
    """
    
    def __init__(self):
        """Initialize the cron job"""
        self.settings = get_settings()
        self.supabase_client = get_supabase_client()
        self.monitor = get_monitor()
        self.retry_handler = get_retry_handler()
        self.start_time = get_current_timestamp()
        
        # Statistics tracking
        self.stats = {
            'users_processed': 0,
            'scores_updated': 0,
            'errors': 0,
            'start_time': self.start_time,
            'end_time': None,
            'duration_seconds': 0,
            'retry_attempts': 0,
            'partial_failures': 0
        }
    
    def validate_environment(self) -> bool:
        """
        Validate that the environment is properly configured
        
        Returns:
            True if environment is valid, False otherwise
        """
        logger.info("Validating environment for cron job...")
        
        # Check configuration
        if not self.settings.validate():
            logger.error("Configuration validation failed")
            return False
        
        # Check database connection
        if not self.supabase_client.health_check():
            logger.error("Database health check failed")
            return False
        
        # Check ML pipeline
        try:
            ml_pipeline = get_ml_pipeline()
            if ml_pipeline is None:
                logger.error("ML pipeline not initialized")
                return False
        except Exception as e:
            logger.error(f"ML pipeline validation failed: {str(e)}")
            return False
        
        logger.info("Environment validation passed")
        return True
    
    def fetch_user_features(self) -> List[Dict[str, Any]]:
        """
        Fetch all users and their features from the database with retry logic
        
        Returns:
            List of user feature records
        """
        def _fetch_features():
            logger.info("Fetching user features from database...")
            
            # Query to get users with their features
            response = self.supabase_client.client.table('user_features').select(
                'user_id, o, c, e, a, n, total_external_emails, '
                'total_emails_sent, total_attachments, avg_email_size'
            ).execute()
            
            if not response.data:
                logger.warning("No user features found in database")
                return []
            
            user_features = response.data
            logger.info(f"Fetched features for {len(user_features)} users")
            
            return user_features
        
        try:
            # Use retry handler for database operations
            return self.retry_handler.retry_with_backoff(_fetch_features)
            
        except Exception as e:
            logger.error(f"Error fetching user features after retries: {str(e)}")
            self.stats['errors'] += 1
            
            # Send alert for critical failure
            self.monitor.send_alert(
                'error',
                f'Failed to fetch user features: {str(e)}',
                {'operation': 'fetch_user_features', 'error': str(e)}
            )
            
            return []
    
    def check_db_admin_visits(self, user_id: str) -> int:
        """
        Check the number of DB admin page visits for a user in the last 7 days
        
        Args:
            user_id: User UUID to check visits for
            
        Returns:
            Number of DB admin page visits in the last 7 days
        """
        try:
            from datetime import timedelta
            
            # Calculate 7 days ago
            seven_days_ago = (get_current_timestamp() - timedelta(days=7)).isoformat()
            
            # Query page visits for this user to /db-admin in the last 7 days
            response = self.supabase_client.client.table('page_visits').select('id').eq(
                'user_id', user_id
            ).eq(
                'page_path', '/db-admin'
            ).gte(
                'visit_timestamp', seven_days_ago
            ).execute()
            
            visit_count = len(response.data) if response.data else 0
            
            if visit_count > 0:
                logger.debug(f"User {user_id} has {visit_count} DB admin visits in last 7 days")
            
            return visit_count
            
        except Exception as e:
            logger.error(f"Error checking DB admin visits for user {user_id}: {str(e)}")
            return 0

    def process_risk_scores(self, user_features: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Process user features through ML pipeline to calculate risk scores with dynamic adjustments
        
        Args:
            user_features: List of user feature records
            
        Returns:
            List of risk score records ready for database insertion
        """
        try:
            logger.info(f"Processing risk scores for {len(user_features)} users...")
            
            if not user_features:
                logger.warning("No user features to process")
                return []
            
            # Convert to DataFrame for ML pipeline
            import pandas as pd
            features_df = pd.DataFrame(user_features)
            
            # Calculate base risk scores using ML pipeline
            risk_results = calculate_risk_scores(features_df)
            
            logger.info(f"Calculated base risk scores for {len(risk_results)} users")
            
            # Process results and apply dynamic adjustments
            risk_score_records = []
            current_time = get_current_timestamp().isoformat()
            penalty_applied_count = 0
            
            for _, row in risk_results.iterrows():
                user_id = row['user_id']
                base_risk_score = float(row['risk_score'])
                scaled_features = row['scaled_features']
                
                # Check for DB admin page visits and apply penalty if needed
                db_admin_visits = self.check_db_admin_visits(user_id)
                penalty_applied = False
                final_risk_score = base_risk_score
                
                if db_admin_visits > self.settings.DB_ADMIN_VISIT_THRESHOLD:
                    # Apply risk penalty for frequent DB admin access
                    penalty_points = 5.0  # Fixed penalty amount
                    final_risk_score = min(base_risk_score + penalty_points, self.settings.MAX_RISK_SCORE)
                    penalty_applied = True
                    penalty_applied_count += 1
                    
                    logger.warning(f"Risk penalty applied to user {user_id}: {db_admin_visits} DB admin visits "
                                 f"(threshold: {self.settings.DB_ADMIN_VISIT_THRESHOLD}), "
                                 f"score adjusted from {base_risk_score:.2f} to {final_risk_score:.2f}")
                
                # Generate recommendations for this user
                try:
                    import numpy as np
                    recommendations_data = get_recommendations(
                        np.array(scaled_features), 
                        base_risk_score  # Use base score for recommendations generation
                    )
                    
                    top_risk_factors = recommendations_data.get('top_risk_factors', [])
                    recommendations = recommendations_data.get('recommendations', [])
                    
                    # Add penalty-specific recommendation if penalty was applied
                    if penalty_applied:
                        penalty_recommendation = "NOTICE: Frequent access to sensitive DB Admin page detected. Activity logged."
                        recommendations.insert(0, penalty_recommendation)  # Prepend to recommendations
                    
                except Exception as e:
                    logger.error(f"Error generating recommendations for user {user_id}: {str(e)}")
                    top_risk_factors = ['General Risk Indicators']
                    recommendations = [
                        'Implement additional security monitoring',
                        'Provide security awareness training',
                        'Review access permissions regularly'
                    ]
                    
                    # Still add penalty recommendation if penalty was applied
                    if penalty_applied:
                        penalty_recommendation = "NOTICE: Frequent access to sensitive DB Admin page detected. Activity logged."
                        recommendations.insert(0, penalty_recommendation)
                
                # Create risk score record with final adjusted score
                risk_record = {
                    'user_id': user_id,
                    'score': final_risk_score,
                    'top_risk_factors': top_risk_factors,
                    'recommendations': recommendations,
                    'last_updated': current_time
                }
                
                risk_score_records.append(risk_record)
                
                logger.debug(f"Processed user {user_id}: base_score={base_risk_score:.2f}, "
                           f"final_score={final_risk_score:.2f}, penalty={penalty_applied}, "
                           f"db_visits={db_admin_visits}, factors={len(top_risk_factors)}")
            
            logger.info(f"Generated {len(risk_score_records)} risk score records")
            if penalty_applied_count > 0:
                logger.warning(f"Applied risk penalties to {penalty_applied_count} users for frequent DB admin access")
                
                # Update stats for monitoring
                self.stats['penalty_applied_count'] = penalty_applied_count
                self.stats['penalty_threshold'] = self.settings.DB_ADMIN_VISIT_THRESHOLD
                
                # Send monitoring alert for penalty applications
                self.monitor.send_alert(
                    'warning',
                    f'Risk penalties applied to {penalty_applied_count} users for suspicious DB admin access',
                    {
                        'penalty_count': penalty_applied_count,
                        'threshold': self.settings.DB_ADMIN_VISIT_THRESHOLD,
                        'total_users_processed': len(risk_score_records)
                    }
                )
            else:
                self.stats['penalty_applied_count'] = 0
                self.stats['penalty_threshold'] = self.settings.DB_ADMIN_VISIT_THRESHOLD
            
            return risk_score_records
            
        except Exception as e:
            logger.error(f"Error processing risk scores: {str(e)}")
            return []
    
    def update_risk_scores_database(self, risk_score_records: List[Dict[str, Any]]) -> bool:
        """
        Update the risk_scores table with new scores
        
        Args:
            risk_score_records: List of risk score records to insert/update
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Updating database with {len(risk_score_records)} risk score records...")
            
            if not risk_score_records:
                logger.warning("No risk score records to update")
                return True
            
            # Process in batches to avoid overwhelming the database
            batch_size = 100
            batches = [
                risk_score_records[i:i + batch_size] 
                for i in range(0, len(risk_score_records), batch_size)
            ]
            
            successful_updates = 0
            
            for i, batch in enumerate(batches):
                logger.info(f"Processing batch {i + 1}/{len(batches)} ({len(batch)} records)")
                
                def _update_batch():
                    return self.supabase_client.client.table('risk_scores').upsert(
                        batch,
                        on_conflict='user_id'
                    ).execute()
                
                try:
                    # Use retry handler for database operations
                    response = self.retry_handler.retry_with_backoff(_update_batch)
                    
                    if response.data:
                        successful_updates += len(response.data)
                        logger.info(f"Successfully updated batch {i + 1}")
                    else:
                        logger.error(f"No data returned for batch {i + 1}")
                        self.stats['errors'] += len(batch)
                        self.stats['partial_failures'] += 1
                        
                except Exception as batch_error:
                    logger.error(f"Error updating batch {i + 1} after retries: {str(batch_error)}")
                    self.stats['errors'] += len(batch)
                    self.stats['partial_failures'] += 1
                    
                    # Send alert for batch failure
                    self.monitor.send_alert(
                        'warning',
                        f'Batch update failed: batch {i + 1}/{len(batches)}',
                        {
                            'batch_number': i + 1,
                            'batch_size': len(batch),
                            'error': str(batch_error)
                        }
                    )
                    continue
            
            self.stats['scores_updated'] = successful_updates
            logger.info(f"Successfully updated {successful_updates}/{len(risk_score_records)} risk score records")
            
            return successful_updates > 0
            
        except Exception as e:
            logger.error(f"Error updating risk scores database: {str(e)}")
            return False
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """
        Generate a summary report of the cron job execution
        
        Returns:
            Summary report dictionary
        """
        try:
            # Calculate duration
            end_time = get_current_timestamp()
            duration = (end_time - self.start_time).total_seconds()
            
            self.stats['end_time'] = end_time
            self.stats['duration_seconds'] = duration
            
            # Get database statistics
            try:
                # Count total users
                users_response = self.supabase_client.client.table('users').select('id').execute()
                total_users = len(users_response.data) if users_response.data else 0
                
                # Count users with features
                features_response = self.supabase_client.client.table('user_features').select('user_id').execute()
                users_with_features = len(features_response.data) if features_response.data else 0
                
                # Count users with risk scores
                scores_response = self.supabase_client.client.table('risk_scores').select('user_id').execute()
                users_with_scores = len(scores_response.data) if scores_response.data else 0
                
                self.stats.update({
                    'total_users': total_users,
                    'users_with_features': users_with_features,
                    'users_with_scores': users_with_scores,
                    'coverage_percentage': (users_with_scores / total_users * 100) if total_users > 0 else 0
                })
                
            except Exception as e:
                logger.error(f"Error gathering database statistics: {str(e)}")
                self.stats.update({
                    'total_users': 0,
                    'users_with_features': 0,
                    'users_with_scores': 0,
                    'coverage_percentage': 0
                })
            
            return self.stats
            
        except Exception as e:
            logger.error(f"Error generating summary report: {str(e)}")
            return self.stats
    
    def run(self) -> bool:
        """
        Run the complete cron job process
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Starting daily risk score calculation cron job...")
            logger.info(f"Start time: {self.start_time}")
            
            # Step 1: Validate environment
            if not self.validate_environment():
                logger.error("Environment validation failed - aborting cron job")
                return False
            
            # Step 2: Fetch user features
            user_features = self.fetch_user_features()
            if not user_features:
                logger.error("No user features found - aborting cron job")
                return False
            
            self.stats['users_processed'] = len(user_features)
            
            # Step 3: Process risk scores
            risk_score_records = self.process_risk_scores(user_features)
            if not risk_score_records:
                logger.error("No risk scores generated - aborting cron job")
                return False
            
            # Step 4: Update database
            success = self.update_risk_scores_database(risk_score_records)
            if not success:
                logger.error("Database update failed")
                return False
            
            # Step 5: Generate summary report
            summary = self.generate_summary_report()
            
            # Determine job status
            if summary['errors'] == 0:
                job_status = 'success'
            elif summary['scores_updated'] > 0:
                job_status = 'partial'
            else:
                job_status = 'failure'
            
            # Log execution to monitoring system
            self.monitor.log_job_execution('risk_score_calculation', job_status, summary)
            
            # Send alerts based on job status
            if job_status == 'failure':
                self.monitor.send_alert(
                    'error',
                    'Risk score calculation job failed completely',
                    summary
                )
            elif job_status == 'partial':
                self.monitor.send_alert(
                    'warning',
                    f'Risk score calculation completed with {summary["errors"]} errors',
                    summary
                )
            elif summary.get('coverage_percentage', 0) < 80:
                self.monitor.send_alert(
                    'warning',
                    f'Low coverage: only {summary.get("coverage_percentage", 0):.1f}% of users have risk scores',
                    summary
                )
            
            # Log summary
            logger.info("Cron job completed!")
            logger.info("Summary Report:")
            logger.info(f"  Status: {job_status}")
            logger.info(f"  Duration: {summary['duration_seconds']:.2f} seconds")
            logger.info(f"  Users processed: {summary['users_processed']}")
            logger.info(f"  Scores updated: {summary['scores_updated']}")
            logger.info(f"  Errors: {summary['errors']}")
            logger.info(f"  Partial failures: {summary.get('partial_failures', 0)}")
            logger.info(f"  Retry attempts: {summary.get('retry_attempts', 0)}")
            logger.info(f"  Risk penalties applied: {summary.get('penalty_applied_count', 0)}")
            logger.info(f"  DB admin visit threshold: {summary.get('penalty_threshold', 'unknown')}")
            logger.info(f"  Total users: {summary.get('total_users', 'unknown')}")
            logger.info(f"  Users with features: {summary.get('users_with_features', 'unknown')}")
            logger.info(f"  Users with scores: {summary.get('users_with_scores', 'unknown')}")
            logger.info(f"  Coverage: {summary.get('coverage_percentage', 0):.1f}%")
            
            return job_status == 'success'
            
        except Exception as e:
            logger.error(f"Cron job failed with unexpected error: {str(e)}")
            
            # Log failure and send critical alert
            self.stats['end_time'] = get_current_timestamp()
            self.stats['duration_seconds'] = (self.stats['end_time'] - self.start_time).total_seconds()
            
            self.monitor.log_job_execution('risk_score_calculation', 'failure', self.stats)
            self.monitor.send_alert(
                'error',
                f'Critical cron job failure: {str(e)}',
                {'error': str(e), 'stats': self.stats}
            )
            
            return False

def main():
    """Main function to run the cron job"""
    print("Insider Threat Dashboard - Daily Risk Score Calculation")
    print("=" * 60)
    
    try:
        # Initialize ML pipeline
        logger.info("Initializing ML pipeline...")
        initialize_ml_pipeline()
        logger.info("ML pipeline initialized successfully")
        
        # Create and run cron job
        cron_job = RiskScoreCronJob()
        success = cron_job.run()
        
        if success:
            print("\n✅ Daily risk score calculation completed successfully!")
            logger.info("Cron job execution completed successfully")
        else:
            print("\n❌ Daily risk score calculation failed!")
            logger.error("Cron job execution failed")
        
        return success
        
    except Exception as e:
        logger.error(f"Cron job startup failed: {str(e)}")
        print(f"\n💥 Cron job error: {str(e)}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)