import * as vscode from 'vscode';

export enum LogLevel {
    DEBUG = 0,
    INFO = 1,
    WARN = 2,
    ERROR = 3
}

export class Logger {
    private static instance: Logger;
    private outputChannel: vscode.OutputChannel;
    private logLevel: LogLevel;

    private constructor() {
        this.outputChannel = vscode.window.createOutputChannel('AI Code Explainer');
        this.logLevel = this.getLogLevel();
    }

    static getInstance(): Logger {
        if (!Logger.instance) {
            Logger.instance = new Logger();
        }
        return Logger.instance;
    }

    private getLogLevel(): LogLevel {
        const config = vscode.workspace.getConfiguration('aiExplainer');
        const level = config.get<string>('logLevel', 'info').toLowerCase();
        
        switch (level) {
            case 'debug': return LogLevel.DEBUG;
            case 'info': return LogLevel.INFO;
            case 'warn': return LogLevel.WARN;
            case 'error': return LogLevel.ERROR;
            default: return LogLevel.INFO;
        }
    }

    debug(message: string, ...args: any[]) {
        if (this.logLevel <= LogLevel.DEBUG) {
            this.log('DEBUG', message, args);
        }
    }

    info(message: string, ...args: any[]) {
        if (this.logLevel <= LogLevel.INFO) {
            this.log('INFO', message, args);
        }
    }

    warn(message: string, ...args: any[]) {
        if (this.logLevel <= LogLevel.WARN) {
            this.log('WARN', message, args);
            vscode.window.showWarningMessage(message);
        }
    }

    error(message: string, ...args: any[]) {
        if (this.logLevel <= LogLevel.ERROR) {
            this.log('ERROR', message, args);
            vscode.window.showErrorMessage(message);
        }
    }

    private log(level: string, message: string, args: any[]) {
        const timestamp = new Date().toISOString();
        const formattedArgs = args.length > 0 ? JSON.stringify(args) : '';
        const logMessage = `[${timestamp}] [${level}] ${message} ${formattedArgs}`;
        
        this.outputChannel.appendLine(logMessage);
        
        // Also log to console in development
        if (process.env.NODE_ENV === 'development') {
            console.log(logMessage);
        }
    }

    show() {
        this.outputChannel.show();
    }

    hide() {
        this.outputChannel.hide();
    }

    dispose() {
        this.outputChannel.dispose();
    }
}

export const logger = Logger.getInstance();