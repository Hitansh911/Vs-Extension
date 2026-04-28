import redis
import json
import hashlib
from typing import Optional, Any, Dict
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

class CacheService:
    """Service for caching code analysis results"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        try:
            self.redis = redis.from_url(redis_url, decode_responses=True)
            self.redis.ping()
            self.available = True
            logger.info("Redis cache connected successfully")
        except Exception as e:
            logger.warning(f"Redis not available: {e}. Running without cache.")
            self.available = False
            self._fallback_cache = {}
    
    def get_analysis(self, code: str, language: str) -> Optional[Dict]:
        """Get cached analysis result"""
        if not code:
            return None
        
        cache_key = self._generate_key(code, language)
        
        if self.available:
            try:
                cached = self.redis.get(cache_key)
                if cached:
                    logger.debug(f"Cache hit for key: {cache_key}")
                    return json.loads(cached)
            except Exception as e:
                logger.error(f"Redis get error: {e}")
        
        # Fallback to in-memory cache
        if cache_key in self._fallback_cache:
            return self._fallback_cache[cache_key]
        
        return None
    
    def set_analysis(self, 
                    code: str, 
                    language: str, 
                    result: Dict, 
                    ttl: int = 3600) -> bool:
        """Cache analysis result"""
        if not code:
            return False
        
        cache_key = self._generate_key(code, language)
        
        if self.available:
            try:
                self.redis.setex(
                    cache_key,
                    ttl,
                    json.dumps(result)
                )
                logger.debug(f"Cached analysis for key: {cache_key}")
                return True
            except Exception as e:
                logger.error(f"Redis set error: {e}")
        
        # Fallback to in-memory cache
        self._fallback_cache[cache_key] = result
        return True
    
    def invalidate(self, code: str, language: str) -> bool:
        """Invalidate cached analysis"""
        cache_key = self._generate_key(code, language)
        
        if self.available:
            try:
                self.redis.delete(cache_key)
                return True
            except:
                pass
        
        self._fallback_cache.pop(cache_key, None)
        return True
    
    def clear_all(self) -> bool:
        """Clear all cached analyses"""
        if self.available:
            try:
                self.redis.flushdb()
                return True
            except:
                pass
        
        self._fallback_cache.clear()
        return True
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        if self.available:
            try:
                info = self.redis.info()
                return {
                    "type": "redis",
                    "keys": self.redis.dbsize(),
                    "memory_used": info.get('used_memory_human', 'unknown'),
                    "uptime": info.get('uptime_in_seconds', 0)
                }
            except:
                pass
        
        return {
            "type": "memory",
            "keys": len(self._fallback_cache),
            "memory_used": f"{len(json.dumps(self._fallback_cache))} bytes"
        }
    
    def _generate_key(self, code: str, language: str) -> str:
        """Generate cache key from code and language"""
        # Hash the code for consistent key
        code_hash = hashlib.sha256(code.encode()).hexdigest()[:16]
        return f"analysis:{language}:{code_hash}"
    
    def get_cached_summary(self, code_hash: str) -> Optional[Dict]:
        """Get cached summary by hash"""
        if not self.available:
            return None
        
        try:
            cached = self.redis.get(f"summary:{code_hash}")
            return json.loads(cached) if cached else None
        except:
            return None
    
    def cache_summary(self, code_hash: str, summary: Dict, ttl: int = 7200) -> bool:
        """Cache a code summary"""
        if not self.available:
            return False
        
        try:
            self.redis.setex(
                f"summary:{code_hash}",
                ttl,
                json.dumps(summary)
            )
            return True
        except:
            return False