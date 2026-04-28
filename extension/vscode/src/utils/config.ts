import * as vscode from 'vscode';

export class ExtensionConfig {
    private static instance: ExtensionConfig;

    static getInstance(): ExtensionConfig {
        if (!ExtensionConfig.instance) {
            ExtensionConfig.instance = new ExtensionConfig();
        }
        return ExtensionConfig.instance;
    }

    get apiUrl(): string {
        return this.getConfig<string>('apiUrl', 'http://localhost:8000');
    }

    get apiKey(): string {
        return this.getConfig<string>('apiKey', '');
    }

    get autoDetectErrors(): boolean {
        return this.getConfig<boolean>('autoDetectErrors', false);
    }

    get autoDetectOnOpen(): boolean {
        return this.getConfig<boolean>('autoDetectOnOpen', false);
    }

    get enableCodeLens(): boolean {
        return this.getConfig<boolean>('enableCodeLens', true);
    }

    get enableHover(): boolean {
        return this.getConfig<boolean>('enableHover', true);
    }

    get enableAutoComplete(): boolean {
        return this.getConfig<boolean>('enableAutoComplete', true);
    }

    get maxCodeLength(): number {
        return this.getConfig<number>('maxCodeLength', 10000);
    }

    get timeoutMs(): number {
        return this.getConfig<number>('timeoutMs', 30000);
    }

    get logLevel(): string {
        return this.getConfig<string>('logLevel', 'info');
    }

    get visualizationTheme(): string {
        return this.getConfig<string>('visualizationTheme', 'light');
    }

    get cacheEnabled(): boolean {
        return this.getConfig<boolean>('cacheEnabled', true);
    }

    get cacheTTL(): number {
        return this.getConfig<number>('cacheTTL', 3600);
    }

    private getConfig<T>(key: string, defaultValue: T): T {
        return vscode.workspace
            .getConfiguration('aiExplainer')
            .get<T>(key, defaultValue);
    }

    async update(key: string, value: any): Promise<void> {
        await vscode.workspace
            .getConfiguration('aiExplainer')
            .update(key, value, vscode.ConfigurationTarget.Global);
    }

    getAll(): Record<string, any> {
        return {
            apiUrl: this.apiUrl,
            autoDetectErrors: this.autoDetectErrors,
            autoDetectOnOpen: this.autoDetectOnOpen,
            enableCodeLens: this.enableCodeLens,
            enableHover: this.enableHover,
            enableAutoComplete: this.enableAutoComplete,
            maxCodeLength: this.maxCodeLength,
            timeoutMs: this.timeoutMs,
            logLevel: this.logLevel,
            visualizationTheme: this.visualizationTheme,
            cacheEnabled: this.cacheEnabled,
            cacheTTL: this.cacheTTL
        };
    }
}

export const config = ExtensionConfig.getInstance();