# app/core/confirmation/confirmation_storage.py
"""
Storage layer for confirmation system using Neo4j
Handles persistence of confirmation requests and verification codes
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import random
import string

from .confirmation_types import (
    ConfirmationRecord,
    ConfirmationStatus,
    ConfirmationFactor,
    VerificationCode
)
from ..neo4j_db import neo4j_manager

logger = logging.getLogger(__name__)


class ConfirmationStorage:
    """Neo4j-based storage for confirmations"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
    
    async def store_confirmation(self, record: ConfirmationRecord):
        """Store new confirmation record"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    CREATE (c:Confirmation {
                        confirmation_id: $confirmation_id,
                        tool_name: $tool_name,
                        action: $action,
                        params: $params,
                        user_id: $user_id,
                        user_email: $user_email,
                        user_phone: $user_phone,
                        thread_id: $thread_id,
                        risk_level: $risk_level,
                        required_factors: $required_factors,
                        status: $status,
                        created_at: $created_at,
                        expires_at: $expires_at,
                        verified_at: $verified_at,
                        executed_at: $executed_at,
                        failed_attempts: $failed_attempts,
                        execution_result: $execution_result,
                        error_message: $error_message
                    })
                """, 
                    confirmation_id=record.confirmation_id,
                    tool_name=record.request.tool_name,
                    action=record.request.action,
                    params=str(record.request.params),  # Store as string for simplicity
                    user_id=record.request.user_id,
                    user_email=record.request.user_email,
                    user_phone=record.request.user_phone,
                    thread_id=record.request.thread_id,
                    risk_level=record.request.risk_level.value,
                    required_factors=[f.value for f in record.request.required_factors],
                    status=record.status.value,
                    created_at=record.created_at.isoformat(),
                    expires_at=record.expires_at.isoformat(),
                    verified_at=record.verified_at.isoformat() if record.verified_at else None,
                    executed_at=record.executed_at.isoformat() if record.executed_at else None,
                    failed_attempts=record.failed_attempts,
                    execution_result=str(record.execution_result) if record.execution_result else None,
                    error_message=record.error_message
                )
                
                logger.info(f"Stored confirmation: {record.confirmation_id}")
                
        except Exception as e:
            logger.error(f"Failed to store confirmation {record.confirmation_id}: {str(e)}")
            raise
    
    async def get_confirmation(self, confirmation_id: str) -> Optional[ConfirmationRecord]:
        """Get confirmation record by ID"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (c:Confirmation {confirmation_id: $confirmation_id})
                    RETURN c
                """, confirmation_id=confirmation_id)
                
                record = await result.single()
                if not record:
                    return None
                
                c = record["c"]
                
                # Parse stored parameters
                import json
                params = json.loads(c["params"]) if c["params"] else {}
                execution_result = json.loads(c["execution_result"]) if c["execution_result"] else None
                
                # Create request object
                from .confirmation_types import ConfirmationRequest, RiskLevel, ConfirmationFactor
                
                request = ConfirmationRequest(
                    tool_name=c["tool_name"],
                    action=c["action"],
                    params=params,
                    user_id=c["user_id"],
                    user_email=c["user_email"],
                    user_phone=c["user_phone"],
                    thread_id=c["thread_id"],
                    risk_level=RiskLevel(c["risk_level"]),
                    required_factors=[ConfirmationFactor(f) for f in c["required_factors"]]
                )
                
                # Create confirmation record
                return ConfirmationRecord(
                    confirmation_id=c["confirmation_id"],
                    request=request,
                    status=ConfirmationStatus(c["status"]),
                    created_at=datetime.fromisoformat(c["created_at"]),
                    expires_at=datetime.fromisoformat(c["expires_at"]),
                    verified_at=datetime.fromisoformat(c["verified_at"]) if c["verified_at"] else None,
                    executed_at=datetime.fromisoformat(c["executed_at"]) if c["executed_at"] else None,
                    failed_attempts=c["failed_attempts"],
                    execution_result=execution_result,
                    error_message=c["error_message"]
                )
                
        except Exception as e:
            logger.error(f"Failed to get confirmation {confirmation_id}: {str(e)}")
            return None
    
    async def update_status(self, confirmation_id: str, status: ConfirmationStatus):
        """Update confirmation status"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (c:Confirmation {confirmation_id: $confirmation_id})
                    SET c.status = $status
                """, confirmation_id=confirmation_id, status=status.value)
                
                logger.info(f"Updated confirmation {confirmation_id} status to {status.value}")
                
        except Exception as e:
            logger.error(f"Failed to update confirmation status {confirmation_id}: {str(e)}")
            raise
    
    async def update_verified_at(self, confirmation_id: str, verified_at: datetime):
        """Update verification timestamp"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (c:Confirmation {confirmation_id: $confirmation_id})
                    SET c.verified_at = $verified_at,
                        c.status = $status
                """, 
                    confirmation_id=confirmation_id,
                    verified_at=verified_at.isoformat(),
                    status=ConfirmationStatus.CONFIRMED.value
                )
                
        except Exception as e:
            logger.error(f"Failed to update verified_at for {confirmation_id}: {str(e)}")
            raise
    
    async def update_executed_at(
        self, 
        confirmation_id: str, 
        executed_at: datetime, 
        execution_result: Dict
    ):
        """Update execution timestamp and result"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (c:Confirmation {confirmation_id: $confirmation_id})
                    SET c.executed_at = $executed_at,
                        c.execution_result = $execution_result,
                        c.status = $status
                """, 
                    confirmation_id=confirmation_id,
                    executed_at=executed_at.isoformat(),
                    execution_result=str(execution_result),
                    status=ConfirmationStatus.CONFIRMED.value
                )
                
        except Exception as e:
            logger.error(f"Failed to update executed_at for {confirmation_id}: {str(e)}")
            raise
    
    async def update_error_message(self, confirmation_id: str, error_message: str):
        """Update error message and mark as failed"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (c:Confirmation {confirmation_id: $confirmation_id})
                    SET c.error_message = $error_message,
                        c.status = $status
                """, 
                    confirmation_id=confirmation_id,
                    error_message=error_message,
                    status=ConfirmationStatus.FAILED.value
                )
                
        except Exception as e:
            logger.error(f"Failed to update error message for {confirmation_id}: {str(e)}")
            raise
    
    async def increment_failed_attempts(self, confirmation_id: str):
        """Increment failed attempts counter"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (c:Confirmation {confirmation_id: $confirmation_id})
                    SET c.failed_attempts = c.failed_attempts + 1
                """, confirmation_id=confirmation_id)
                
        except Exception as e:
            logger.error(f"Failed to increment failed attempts for {confirmation_id}: {str(e)}")
            raise
    
    async def store_verification_code(
        self,
        confirmation_id: str,
        factor: ConfirmationFactor,
        code: str,
        expires_at: datetime
    ):
        """Store verification code"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    CREATE (v:VerificationCode {
                        confirmation_id: $confirmation_id,
                        factor: $factor,
                        code: $code,
                        used: false,
                        created_at: $created_at,
                        expires_at: $expires_at
                    })
                """, 
                    confirmation_id=confirmation_id,
                    factor=factor.value,
                    code=code,
                    created_at=datetime.utcnow().isoformat(),
                    expires_at=expires_at.isoformat()
                )
                
                logger.info(f"Stored verification code for {confirmation_id}:{factor.value}")
                
        except Exception as e:
            logger.error(f"Failed to store verification code for {confirmation_id}:{factor.value}: {str(e)}")
            raise
    
    async def get_verification_code(
        self,
        confirmation_id: str,
        factor: ConfirmationFactor
    ) -> Optional[VerificationCode]:
        """Get verification code"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (v:VerificationCode {
                        confirmation_id: $confirmation_id,
                        factor: $factor
                    })
                    RETURN v
                """, confirmation_id=confirmation_id, factor=factor.value)
                
                record = await result.single()
                if not record:
                    return None
                
                v = record["v"]
                return VerificationCode(
                    confirmation_id=v["confirmation_id"],
                    factor=ConfirmationFactor(v["factor"]),
                    code=v["code"],
                    used=v["used"],
                    created_at=datetime.fromisoformat(v["created_at"]),
                    expires_at=datetime.fromisoformat(v["expires_at"])
                )
                
        except Exception as e:
            logger.error(f"Failed to get verification code for {confirmation_id}:{factor.value}: {str(e)}")
            return None
    
    async def mark_code_used(self, confirmation_id: str, factor: ConfirmationFactor):
        """Mark verification code as used"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (v:VerificationCode {
                        confirmation_id: $confirmation_id,
                        factor: $factor
                    })
                    SET v.used = true
                """, confirmation_id=confirmation_id, factor=factor.value)
                
        except Exception as e:
            logger.error(f"Failed to mark code as used for {confirmation_id}:{factor.value}: {str(e)}")
            raise
    
    def generate_verification_code(self, length: int = 6) -> str:
        """Generate random verification code"""
        return ''.join(random.choices(string.digits, k=length))
    
    async def cleanup_expired_confirmations(self):
        """Clean up expired confirmations and codes"""
        try:
            async with self.neo4j_manager.get_session() as session:
                # Mark expired confirmations
                await session.run("""
                    MATCH (c:Confirmation)
                    WHERE c.expires_at < datetime()
                    AND c.status IN ['pending']
                    SET c.status = 'expired'
                """)
                
                # Delete expired verification codes
                await session.run("""
                    MATCH (v:VerificationCode)
                    WHERE v.expires_at < datetime()
                    DELETE v
                """)
                
                logger.info("Cleaned up expired confirmations and verification codes")
                
        except Exception as e:
            logger.error(f"Failed to cleanup expired data: {str(e)}")