import * as vscode from 'vscode';
import { ApiClient } from '../services/apiClient';

export class AICompletionProvider implements vscode.CompletionItemProvider {
    private apiClient: ApiClient;

    constructor() {
        this.apiClient = new ApiClient();
    }

    async provideCompletionItems(
        document: vscode.TextDocument,
        position: vscode.Position,
        token: vscode.CancellationToken,
        context: vscode.CompletionContext
    ): Promise<vscode.CompletionItem[] | vscode.CompletionList> {
        const config = vscode.workspace.getConfiguration('aiExplainer');
        if (!config.get('enableAutoComplete', true)) {
            return [];
        }

        // Get the current line and context
        const linePrefix = document.lineAt(position).text.substr(0, position.character);
        
        // Only trigger AI completion for specific patterns
        if (!this.shouldTriggerCompletion(linePrefix, context)) {
            return [];
        }

        try {
            // Get surrounding context
            const startLine = Math.max(0, position.line - 5);
            const endLine = Math.min(document.lineCount - 1, position.line + 2);
            const contextRange = new vscode.Range(startLine, 0, endLine, 0);
            const codeContext = document.getText(contextRange);

            // Get AI suggestions
            const suggestions = await this.apiClient.suggestCode(codeContext);
            
            if (!suggestions?.suggestions) {
                return [];
            }

            return this.createCompletionItems(suggestions, position);
        } catch (error) {
            console.error('Completion provider error:', error);
            return [];
        }
    }

    private shouldTriggerCompletion(
        linePrefix: string, 
        context: vscode.CompletionContext
    ): boolean {
        // Trigger on explicit request
        if (context.triggerKind === vscode.CompletionTriggerKind.TriggerCharacter) {
            return true;
        }

        // Trigger on common patterns
        const triggerPatterns = [
            /\.$/,
            /\(\s*$/,
            /=\s*$/,
            /import\s+$/,
            /from\s+\w+\s+import\s+$/,
            /def\s+\w+\s*\($/,
            /class\s+\w+\s*[(:]\s*$/,
        ];

        return triggerPatterns.some(pattern => pattern.test(linePrefix));
    }

    private createCompletionItems(
        suggestions: any, 
        position: vscode.Position
    ): vscode.CompletionItem[] {
        const items: vscode.CompletionItem[] = [];

        for (const suggestion of suggestions.suggestions) {
            const item = new vscode.CompletionItem(
                suggestion.suggestion || 'AI Suggestion',
                vscode.CompletionItemKind.Snippet
            );

            item.detail = 'AI Code Explainer';
            item.documentation = new vscode.MarkdownString(
                `### 💡 AI Suggestion\n\n${suggestion.suggestion}\n\n` +
                `*${suggestion.type || 'improvement'}*\n\n` +
                (suggestion.code_change ? 
                    `\`\`\`\n${suggestion.code_change}\n\`\`\`` : '')
            );

            if (suggestion.code_change) {
                item.insertText = new vscode.SnippetString(suggestion.code_change);
            }

            item.sortText = `ai_${suggestions.suggestions.indexOf(suggestion)}`;
            item.filterText = suggestion.suggestion;
            
            // Add command to show explanation
            item.command = {
                command: 'ai-explainer.showHoverInfo',
                title: 'Show AI Explanation',
                arguments: [suggestion]
            };

            items.push(item);
        }

        return items;
    }
}