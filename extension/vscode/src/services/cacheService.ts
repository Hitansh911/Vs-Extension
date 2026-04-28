import * as vscode from 'vscode';
import { logger } from '../utils/logger';

interface CacheEntry {
    data: any;
    timestamp: number;
    ttl: number;
}

export class CacheService {
    private static instance: CacheService;
    private cache: Map<string, CacheEntry>;
    private context: vscode.ExtensionContext;

    private constructor(context: vscode.ExtensionContext) {
        this.context = context;
        this.cache = new Map();
        this.loadFromStorage();
        
        // Clean cache periodically
        setInterval(() => this.cleanExpired(), 300000); // Every 5 minutes
    }

    static getInstance(context?: vscode.ExtensionContext): CacheService {
        if (!CacheService.instance && context) {
            CacheService.instance = new CacheService(context);
        }
        return CacheService.instance;
    }

    get(key: string): any | null {
        const entry = this.cache.get(key);
        
        if (!entry) {
            return null;
        }

        if (this.isExpired(entry)) {
            this.cache.delete(key);
            return null;
        }

        logger.debug(`Cache hit: ${key}`);
        return entry.data;
    }

    set(key: string, data: any, ttl: number = 3600): void {
        const entry: CacheEntry = {
            data,
            timestamp: Date.now(),
            ttl: ttl * 1000 // Convert to milliseconds
        };

        this.cache.set(key, entry);
        this.saveToStorage();
        
        logger.debug(`Cache set: ${key}`);
    }

    delete(key: string): void {
        this.cache.delete(key);
        this.saveToStorage();
    }

    clear(): void {
        this.cache.clear();
        this.saveToStorage();
        logger.info('Cache cleared');
    }

    getSize(): number {
        return this.cache.size;
    }

    private isExpired(entry: CacheEntry): boolean {
        return Date.now() - entry.timestamp > entry.ttl;
    }

    private cleanExpired(): void {
        let cleaned = 0;
        
        for (const [key, entry] of this.cache.entries()) {
            if (this.isExpired(entry)) {
                this.cache.delete(key);
                cleaned++;
            }
        }

        if (cleaned > 0) {
            logger.debug(`Cleaned ${cleaned} expired cache entries`);
            this.saveToStorage();
        }
    }

    private saveToStorage(): void {
        try {
            const serialized = Array.from(this.cache.entries());
            this.context.globalState.update('aiExplainer.cache', serialized);
        } catch (error) {
            logger.error('Failed to save cache to storage', error);
        }
    }

    private loadFromStorage(): void {
        try {
            const stored = this.context.globalState.get<Array<[string, CacheEntry]>>('aiExplainer.cache');
            
            if (stored) {
                this.cache = new Map(stored);
                this.cleanExpired();
                logger.info(`Loaded ${this.cache.size} cached entries`);
            }
        } catch (error) {
            logger.error('Failed to load cache from storage', error);
        }
    }
}