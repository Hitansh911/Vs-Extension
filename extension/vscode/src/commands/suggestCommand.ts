import * as vscode from 'vscode';
import { ApiClient } from '../services/apiClient';

interface Suggestion {
    suggestion: string;
    type?: string;
    code_change?: string;
}

interface SuggestionResult {
    suggestions: Suggestion[];
}

interface QuickPickItemWithIndex extends vscode.QuickPickItem {
    index: number;
}

export class SuggestCommand {
    private apiClient: ApiClient;

    constructor(context: vscode.ExtensionContext) {
        this.apiClient = new ApiClient();
        
        context.subscriptions.push(
            vscode.commands.registerCommand('ai-explainer.suggest', this.execute.bind(this))
        );
        
        context.subscriptions.push(
            vscode.commands.registerCommand('ai-explainer.addComments', this.addComments.bind(this))
        );
        
        context.subscriptions.push(
            vscode.commands.registerCommand('ai-explainer.optimize', this.optimizeCode.bind(this))
        );
    }

    private async execute() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor found');
            return;
        }

        const selection = editor.selection;
        const code = editor.document.getText(selection.isEmpty ? undefined : selection);

        if (!code || !code.trim()) {
            vscode.window.showWarningMessage('Please select code to get suggestions');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "💡 Generating suggestions..."
        }, async () => {
            try {
                const result = await this.apiClient.suggestCode(code);
                
                if (result.suggestions && result.suggestions.length > 0) {
                    await this.showSuggestions(result);
                } else {
                    vscode.window.showInformationMessage('No suggestions available for this code');
                }
            } catch (error) {
                vscode.window.showErrorMessage(`❌ Failed to get suggestions: ${(error as Error).message}`);
                vscode.window.showErrorMessage('Suggest command failed:', `${error}`);
            }
        });
    }

    private async showSuggestions(result: SuggestionResult) {
        const items: QuickPickItemWithIndex[] = result.suggestions.map((suggestion: Suggestion, index: number) => ({
            label: `$(lightbulb) ${suggestion.suggestion.substring(0, 80)}`,
            description: suggestion.type || 'improvement',
            detail: suggestion.suggestion,
            index: index,
            picked: index === 0
        }));

        const selected = await vscode.window.showQuickPick(items, {
            placeHolder: 'Select a suggestion to apply',
            matchOnDescription: true,
            matchOnDetail: true
        });

        if (selected) {
            const suggestion = result.suggestions[selected.index];
            
            if (suggestion.code_change) {
                const action = await vscode.window.showInformationMessage(
                    'Apply this suggestion?',
                    'Apply', 'Show Diff', 'Cancel'
                );

                if (action === 'Apply') {
                    await this.applySuggestion(suggestion);
                } else if (action === 'Show Diff') {
                    await this.showDiff(suggestion);
                }
            }
        }
    }

    private async applySuggestion(suggestion: Suggestion) {
        const editor = vscode.window.activeTextEditor;
        if (!editor) return;

        await editor.edit(editBuilder => {
            const selection = editor.selection;
            if (selection.isEmpty) {
                const fullRange = new vscode.Range(
                    editor.document.positionAt(0),
                    editor.document.positionAt(editor.document.getText().length)
                );
                editBuilder.replace(fullRange, suggestion.code_change!);
            } else {
                editBuilder.replace(selection, suggestion.code_change!);
            }
        });

        vscode.window.showInformationMessage('✅ Suggestion applied');
    }

    private async showDiff(suggestion: Suggestion) {
        const editor = vscode.window.activeTextEditor;
        if (!editor) return;

        const tempDoc = await vscode.workspace.openTextDocument({
            content: suggestion.code_change,
            language: editor.document.languageId
        });

        await vscode.commands.executeCommand('vscode.diff',
            editor.document.uri,
            tempDoc.uri,
            `Original ↔ Suggested (${suggestion.type})`
        );
    }

    private async addComments() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor found');
            return;
        }

        const code = editor.document.getText(editor.selection.isEmpty ? undefined : editor.selection);

        if (!code || !code.trim()) {
            vscode.window.showWarningMessage('Please select code to add comments');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "📝 Adding comments..."
        }, async () => {
            try {
                const result = await this.apiClient.addComments(code);
                
                if (result.commented_code) {
                    await editor.edit(editBuilder => {
                        const selection = editor.selection;
                        if (selection.isEmpty) {
                            const fullRange = new vscode.Range(
                                editor.document.positionAt(0),
                                editor.document.positionAt(editor.document.getText().length)
                            );
                            editBuilder.replace(fullRange, result.commented_code);
                        } else {
                            editBuilder.replace(selection, result.commented_code);
                        }
                    });

                    vscode.window.showInformationMessage(
                        `✅ Added ${result.added_comments || 'explanatory'} comments`
                    );
                }
            } catch (error) {
                vscode.window.showErrorMessage(`❌ Failed to add comments: ${(error as Error).message}`);
            }
        });
    }

    private async optimizeCode() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor found');
            return;
        }

        const code = editor.document.getText(editor.selection.isEmpty ? undefined : editor.selection);

        if (!code || !code.trim()) {
            vscode.window.showWarningMessage('Please select code to optimize');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "⚡ Optimizing code..."
        }, async () => {
            try {
                const result = await this.apiClient.suggestCode(code);
                
                const optimizations = result.suggestions.filter(
                    (s: Suggestion) => s.type === 'optimization' || s.type === 'performance'
                );

                if (optimizations.length > 0) {
                    const action = await vscode.window.showInformationMessage(
                        `Found ${optimizations.length} optimizations`,
                        'Apply All', 'Review', 'Cancel'
                    );

                    if (action === 'Apply All') {
                        for (const opt of optimizations) {
                            if (opt.code_change) {
                                await this.applySuggestion(opt);
                            }
                        }
                    } else if (action === 'Review') {
                        await this.showSuggestions({ suggestions: optimizations });
                    }
                } else {
                    vscode.window.showInformationMessage('No optimizations found');
                }
            } catch (error) {
                vscode.window.showErrorMessage(`❌ Optimization failed: ${(error as Error).message}`);
            }
        });
    }
}