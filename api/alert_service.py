"""
Alert Service for Insider Threat Dashboard

This module handles alert generation, management, and monitoring
for security events and suspicious activities.
"""

import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from enum import Enum

from supabase_client import get_supabase_client
from utils import setup_logger, get_current_timestamp

# Configure logging
logger = setup_logger(__name__)

class AlertType(Enum):
    RISK_SCORE_INCREASE = "RISK_SCORE_INCREASE"
    SENSITIVE_PAGE_ACCESS = "SENSITIVE_PAGE_ACCESS"
    SUSPICIOUS_ACTIVITY = "SUSPICIOUS_ACTIVITY"
    SYSTEM_ANOMALY = "SYSTEM_ANOMALY"

class AlertSeverity(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class AlertStatus(Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    ARCHIVED = "archived"

@dataclass
class AlertCreate:
    user_id: str
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    description: str
    metadata: Dict[str, Any] = None

@dataclass
class Alert:
    id: str
    user_id: str
    user_email: str
    user_name: str
    alert_type: str
    severity: str
    title: str
    description: str
    metadata: Dict[str, Any]
    status: str
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[str]
    resolved_by: Optional[str]
    resolved_at: Optional[str]
    created_at: str
    updated_at: str

class AlertService:
    """Service for managing security alerts"""
    
    def __init__(self):
        self.client = get_supabase_client()
        self.risk_score_threshold = 5.0  # Alert when risk increases by 5+ points
    
    def _parse_metadata(self, metadata):
        """Helper method to safely parse metadata field"""
        if metadata is None:
            return {}
        if isinstance(metadata, dict):
            return metadata
        if isinstance(metadata, str):
            try:
                return json.loads(metadata)
            except (json.JSONDecodeError, ValueError):
                return {}
        return {}
    
    async def create_alert(self, alert_data: AlertCreate) -> Optional[str]:
        """Create a new alert"""
        try:
            current_time = get_current_timestamp().isoformat()
            
            alert_record = {
                "user_id": alert_data.user_id,
                "alert_type": alert_data.alert_type.value,
                "severity": alert_data.severity.value,
                "title": alert_data.title,
                "description": alert_data.description,
                "metadata": json.dumps(alert_data.metadata or {}),
                "status": AlertStatus.ACTIVE.value,
                "created_at": current_time,
                "updated_at": current_time
            }
            
            response = self.client.client.table('alerts').insert(alert_record).execute()
            
            if response.data:
                alert_id = response.data[0]['id']
                logger.info(f"Created alert {alert_id} for user {alert_data.user_id}: {alert_data.title}")
                return alert_id
            else:
                logger.error("Failed to create alert - no data returned")
                return None
                
        except Exception as e:
            logger.error(f"Error creating alert: {str(e)}")
            return None
    
    def get_alerts(self, 
                   user_id: Optional[str] = None,
                   status: Optional[str] = None,
                   severity: Optional[str] = None,
                   alert_type: Optional[str] = None,
                   limit: int = 50,
                   offset: int = 0) -> List[Alert]:
        """Get paginated alerts with filters"""
        try:
            # Build query to get alerts (we'll manually join user info)
            query = self.client.client.table('alerts').select('*')
            
            # Apply filters
            if user_id:
                query = query.eq('user_id', user_id)
            if status:
                query = query.eq('status', status)
            if severity:
                query = query.eq('severity', severity)
            if alert_type:
                query = query.eq('alert_type', alert_type)
            
            # Order by created_at descending and apply pagination
            query = query.order('created_at', desc=True).range(offset, offset + limit - 1)
            
            response = query.execute()
            
            if not response.data:
                return []
            
            # Transform the data into Alert objects
            alerts = []
            for alert_data in response.data:
                # Manual join to get user information
                user_email = 'Unknown'
                user_name = 'Unknown'
                
                if alert_data['user_id']:
                    try:
                        user_response = self.client.client.table('users').select('email, name').eq('id', alert_data['user_id']).execute()
                        if user_response.data:
                            user_info = user_response.data[0]
                            user_email = user_info.get('email', 'Unknown')
                            user_name = user_info.get('name', 'Unknown')
                    except Exception as user_error:
                        logger.warning(f"Failed to fetch user info for alert {alert_data['id']}: {str(user_error)}")
                
                alert = Alert(
                    id=alert_data['id'],
                    user_id=alert_data['user_id'],
                    user_email=user_email,
                    user_name=user_name,
                    alert_type=alert_data['alert_type'],
                    severity=alert_data['severity'],
                    title=alert_data['title'],
                    description=alert_data['description'],
                    metadata=self._parse_metadata(alert_data.get('metadata', {})),
                    status=alert_data['status'],
                    acknowledged_by=alert_data.get('acknowledged_by'),
                    acknowledged_at=alert_data.get('acknowledged_at'),
                    resolved_by=alert_data.get('resolved_by'),
                    resolved_at=alert_data.get('resolved_at'),
                    created_at=alert_data['created_at'],
                    updated_at=alert_data['updated_at']
                )
                alerts.append(alert)
            
            logger.info(f"Retrieved {len(alerts)} alerts")
            return alerts
            
        except Exception as e:
            logger.error(f"Error getting alerts: {str(e)}")
            return []
    
    def get_alert_by_id(self, alert_id: str) -> Optional[Alert]:
        """Get a specific alert by ID"""
        try:
            response = self.client.client.table('alerts').select('*').eq('id', alert_id).execute()
            
            if not response.data:
                return None
            
            alert_data = response.data[0]
            
            # Manual join to get user information
            user_email = 'Unknown'
            user_name = 'Unknown'
            
            if alert_data['user_id']:
                try:
                    user_response = self.client.client.table('users').select('email, name').eq('id', alert_data['user_id']).execute()
                    if user_response.data:
                        user_info = user_response.data[0]
                        user_email = user_info.get('email', 'Unknown')
                        user_name = user_info.get('name', 'Unknown')
                except Exception as user_error:
                    logger.warning(f"Failed to fetch user info for alert {alert_data['id']}: {str(user_error)}")
            
            alert = Alert(
                id=alert_data['id'],
                user_id=alert_data['user_id'],
                user_email=user_email,
                user_name=user_name,
                alert_type=alert_data['alert_type'],
                severity=alert_data['severity'],
                title=alert_data['title'],
                description=alert_data['description'],
                metadata=self._parse_metadata(alert_data.get('metadata', {})),
                status=alert_data['status'],
                acknowledged_by=alert_data.get('acknowledged_by'),
                acknowledged_at=alert_data.get('acknowledged_at'),
                resolved_by=alert_data.get('resolved_by'),
                resolved_at=alert_data.get('resolved_at'),
                created_at=alert_data['created_at'],
                updated_at=alert_data['updated_at']
            )
            
            return alert
            
        except Exception as e:
            logger.error(f"Error getting alert {alert_id}: {str(e)}")
            return None
    
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        """Mark alert as acknowledged"""
        try:
            current_time = get_current_timestamp().isoformat()
            
            update_data = {
                'status': AlertStatus.ACKNOWLEDGED.value,
                'acknowledged_by': user_id,
                'acknowledged_at': current_time,
                'updated_at': current_time
            }
            
            response = self.client.client.table('alerts').update(update_data).eq('id', alert_id).execute()
            
            if response.data:
                logger.info(f"Alert {alert_id} acknowledged by user {user_id}")
                return True
            else:
                logger.error(f"Failed to acknowledge alert {alert_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error acknowledging alert {alert_id}: {str(e)}")
            return False
    
    def resolve_alert(self, alert_id: str, user_id: str) -> bool:
        """Mark alert as resolved"""
        try:
            current_time = get_current_timestamp().isoformat()
            
            update_data = {
                'status': AlertStatus.RESOLVED.value,
                'resolved_by': user_id,
                'resolved_at': current_time,
                'updated_at': current_time
            }
            
            response = self.client.client.table('alerts').update(update_data).eq('id', alert_id).execute()
            
            if response.data:
                logger.info(f"Alert {alert_id} resolved by user {user_id}")
                return True
            else:
                logger.error(f"Failed to resolve alert {alert_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error resolving alert {alert_id}: {str(e)}")
            return False
    
    def get_alert_counts(self) -> Dict[str, int]:
        """Get summary counts of alerts by status and severity"""
        try:
            # Get total counts
            total_response = self.client.client.table('alerts').select('id', count='exact').execute()
            total_count = total_response.count or 0
            
            # Get active alerts
            active_response = self.client.client.table('alerts').select('id', count='exact').eq('status', 'active').execute()
            active_count = active_response.count or 0
            
            # Get high priority alerts
            high_response = self.client.client.table('alerts').select('id', count='exact').in_('severity', ['HIGH', 'CRITICAL']).execute()
            high_priority_count = high_response.count or 0
            
            # Get unacknowledged alerts
            unack_response = self.client.client.table('alerts').select('id', count='exact').eq('status', 'active').execute()
            unacknowledged_count = unack_response.count or 0
            
            return {
                'total': total_count,
                'active': active_count,
                'high_priority': high_priority_count,
                'unacknowledged': unacknowledged_count
            }
            
        except Exception as e:
            logger.error(f"Error getting alert counts: {str(e)}")
            return {'total': 0, 'active': 0, 'high_priority': 0, 'unacknowledged': 0}

class RiskScoreMonitor:
    """Monitor risk score changes and generate alerts"""
    
    def __init__(self, alert_service: AlertService):
        self.alert_service = alert_service
        self.threshold = 5.0
    
    async def check_risk_increase(self, user_id: str, old_score: float, new_score: float, reason: str = ""):
        """Check if risk score increase warrants an alert"""
        increase = new_score - old_score
        
        if increase >= self.threshold:
            # Determine severity based on increase amount
            if increase >= 15:
                severity = AlertSeverity.CRITICAL
            elif increase >= 10:
                severity = AlertSeverity.HIGH
            elif increase >= 7:
                severity = AlertSeverity.MEDIUM
            else:
                severity = AlertSeverity.LOW
            
            alert_data = AlertCreate(
                user_id=user_id,
                alert_type=AlertType.RISK_SCORE_INCREASE,
                severity=severity,
                title=f"Risk Score Increased by {increase:.1f} points",
                description=f"User risk score increased from {old_score:.1f} to {new_score:.1f}" + (f" due to: {reason}" if reason else ""),
                metadata={
                    "old_score": old_score,
                    "new_score": new_score,
                    "increase": increase,
                    "reason": reason,
                    "threshold": self.threshold
                }
            )
            
            await self.alert_service.create_alert(alert_data)

class PageAccessMonitor:
    """Monitor page access and generate alerts for sensitive pages"""
    
    def __init__(self, alert_service: AlertService):
        self.alert_service = alert_service
        self.sensitive_pages = ["/db-admin", "/admin", "/settings"]
    
    async def check_page_access(self, user_id: str, page_path: str, user_agent: str = "", ip_address: str = ""):
        """Check if page access warrants an alert"""
        if any(sensitive in page_path for sensitive in self.sensitive_pages):
            alert_data = AlertCreate(
                user_id=user_id,
                alert_type=AlertType.SENSITIVE_PAGE_ACCESS,
                severity=AlertSeverity.MEDIUM,
                title="Sensitive Page Access Detected",
                description=f"User accessed sensitive page: {page_path}",
                metadata={
                    "page_path": page_path,
                    "user_agent": user_agent,
                    "ip_address": ip_address,
                    "access_time": get_current_timestamp().isoformat()
                }
            )
            
            await self.alert_service.create_alert(alert_data)

# Global instances
alert_service = AlertService()
risk_monitor = RiskScoreMonitor(alert_service)
page_monitor = PageAccessMonitor(alert_service)