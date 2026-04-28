import * as vscode from 'vscode';
import { ApiClient } from '../services/apiClient';

export class AICodeLensProvider implements vscode.CodeLensProvider {
    private apiClient: ApiClient;
    private _onDidChangeCodeLenses: vscode.EventEmitter<void> = new vscode.EventEmitter<void>();
    public readonly onDidChangeCodeLenses: vscode.Event<void> = this._onDidChangeCodeLenses.event;
    private enabled: boolean = true;

    constructor() {
        this.apiClient = new ApiClient();
        
        // Listen for configuration changes
        vscode.workspace.onDidChangeConfiguration((e) => {
            if (e.affectsConfiguration('aiExplainer.enableCodeLens')) {
                this.enabled = vscode.workspace.getConfiguration('aiExplainer')
                    .get('enableCodeLens', true);
                this._onDidChangeCodeLenses.fire();
            }
        });
    }

    public provideCodeLenses(
        document: vscode.TextDocument, 
        token: vscode.CancellationToken
    ): vscode.ProviderResult<vscode.CodeLens[]> {
        if (!this.enabled) {
            return [];
        }

        const codeLenses: vscode.CodeLens[] = [];
        const text = document.getText();

        // Add CodeLens for functions
        const functionRegex = /def\s+(\w+)\s*\(/g;
        let match;
        while ((match = functionRegex.exec(text)) !== null) {
            const position = document.positionAt(match.index);
            const range = new vscode.Range(position, position);
            
            // Explain function CodeLens
            codeLenses.push(new vscode.CodeLens(range, {
                title: '💡 Explain Function',
                command: 'ai-explainer.explainFunction',
                arguments: [match[1], position]
            }));

            // Suggest improvements CodeLens
            codeLenses.push(new vscode.CodeLens(range, {
                title: '🔧 Suggest Improvements',
                command: 'ai-explainer.suggest',
                arguments: [match[1]]
            }));
        }

        // Add CodeLens for classes
        const classRegex = /class\s+(\w+)/g;
        while ((match = classRegex.exec(text)) !== null) {
            const position = document.positionAt(match.index);
            const range = new vscode.Range(position, position);
            
            codeLenses.push(new vscode.CodeLens(range, {
                title: '📊 Class Overview',
                command: 'ai-explainer.explainClass',
                arguments: [match[1]]
            }));
        }

        // Add CodeLens for complex lines
        const lines = text.split('\n');
        for (let i = 0; i < lines.length; i++) {
            const line = lines[i];
            if (this.isComplexLine(line)) {
                const position = new vscode.Position(i, 0);
                const range = new vscode.Range(position, position);
                
                codeLenses.push(new vscode.CodeLens(range, {
                    title: '🔍 Explain This',
                    command: 'ai-explainer.explainLine',
                    arguments: [i + 1]
                }));
            }
        }

        return codeLenses;
    }

    private isComplexLine(line: string): boolean {
        // Check if line is complex enough to warrant explanation
        const trimmed = line.trim();
        if (!trimmed || trimmed.startsWith('#') || trimmed.startsWith('//')) {
            return false;
        }

        // Complex conditions
        if (trimmed.includes(' and ') || trimmed.includes(' or ')) {
            return true;
        }

        // Long lines
        if (trimmed.length > 80) {
            return true;
        }

        // Nested operations
        const bracketCount = (trimmed.match(/[\(\[\{]/g) || []).length;
        if (bracketCount > 3) {
            return true;
        }

        return false;
    }

    public refresh() {
        this._onDidChangeCodeLenses.fire();
    }
}