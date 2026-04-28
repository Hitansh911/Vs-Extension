import * as vscode from 'vscode';
import { ApiClient } from '../services/apiClient';

export class AIHoverProvider implements vscode.HoverProvider {
    private apiClient: ApiClient;
    private cache: Map<string, vscode.Hover> = new Map();

    constructor() {
        this.apiClient = new ApiClient();
    }

    async provideHover(
        document: vscode.TextDocument,
        position: vscode.Position,
        token: vscode.CancellationToken
    ): Promise<vscode.Hover | undefined> {
        const config = vscode.workspace.getConfiguration('aiExplainer');
        if (!config.get('enableHover', true)) {
            return undefined;
        }

        const wordRange = document.getWordRangeAtPosition(position);
        if (!wordRange) {
            return undefined;
        }

        const word = document.getText(wordRange);
        const line = document.lineAt(position.line).text;

        // Check cache first
        const cacheKey = `${document.uri.fsPath}:${position.line}:${word}`;
        if (this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey);
        }

        // Show loading hover
        const loadingHover = new vscode.Hover(
            new vscode.MarkdownString('🔄 Analyzing...')
        );
        this.cache.set(cacheKey, loadingHover);

        try {
            const explanation = await this.getExplanation(word, line, document);
            
            if (explanation) {
                const hoverContent = this.createHoverContent(word, explanation, line);
                this.cache.set(cacheKey, hoverContent);
                return hoverContent;
            }
        } catch (error) {
            console.error('Hover provider error:', error);
            this.cache.delete(cacheKey);
        }

        return undefined;
    }

    private async getExplanation(
        word: string, 
        line: string, 
        document: vscode.TextDocument
    ): Promise<any> {
        // Get context (surrounding lines)
        const startLine = Math.max(0, document.lineAt(document.positionAt(0)).lineNumber);
        const endLine = Math.min(document.lineCount - 1, startLine + 10);
        const contextRange = new vscode.Range(startLine, 0, endLine, 0);
        const context = document.getText(contextRange);

        // Call API for explanation
        const result = await this.apiClient.explainCode(context);
        return result;
    }

    private createHoverContent(word: string, explanation: any, line: string): vscode.Hover {
        const markdown = new vscode.MarkdownString();
        markdown.supportHtml = true;
        markdown.isTrusted = true;

        let content = '';

        // Header
        content += `### 🤖 AI Explanation: \`${word}\`\n\n`;

        // Line explanation
        if (explanation?.line_by_line) {
            const lineExplanation = explanation.line_by_line.find(
                (l: any) => l.code && l.code.includes(word)
            );
            
            if (lineExplanation?.explanation) {
                content += `**What it does:**\n${lineExplanation.explanation}\n\n`;
            }
        }

        // Purpose
        if (explanation?.structure) {
            content += `**Role in Code:**\n`;
            
            if (word.startsWith('def ')) {
                content += `- This is a function definition\n`;
            } else if (word.startsWith('class ')) {
                content += `- This is a class definition\n`;
            } else if (word === 'if' || word === 'elif' || word === 'else') {
                content += `- Control flow statement\n`;
            } else if (word === 'for' || word === 'while') {
                content += `- Loop construct\n`;
            }
        }

        // Quick actions
        content += `\n---\n`;
        content += `[🔍 Explain in Detail](command:ai-explainer.explainLine?${encodeURIComponent(JSON.stringify({line: line}))}) | `;
        content += `[💡 Get Suggestions](command:ai-explainer.suggest) | `;
        content += `[📊 Visualize](command:ai-explainer.showVisualization)\n`;

        markdown.appendMarkdown(content);
        
        return new vscode.Hover(markdown);
    }

    public clearCache() {
        this.cache.clear();
    }
}