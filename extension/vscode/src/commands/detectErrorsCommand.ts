import * as vscode from 'vscode';
import { ApiClient } from '../services/apiClient';
import { ErrorPanel } from '../views/ErrorPanel';

interface CodeError {
    severity: string;
    message: string;
    line?: number;
    column?: number;
}

export class DetectErrorsCommand {
    private apiClient: ApiClient;
    private errorPanel: ErrorPanel;

    constructor(context: vscode.ExtensionContext) {
        this.apiClient = new ApiClient();
        this.errorPanel = new ErrorPanel(context);
        
        context.subscriptions.push(
            vscode.commands.registerCommand('ai-explainer.detectErrors', this.execute.bind(this))
        );
        
        context.subscriptions.push(
            vscode.workspace.onDidSaveTextDocument(async (document) => {
                const config = vscode.workspace.getConfiguration('aiExplainer');
                if (config.get('autoDetectErrors', false)) {
                    await this.analyzeDocument(document);
                }
            })
        );
        
        context.subscriptions.push(
            vscode.window.onDidChangeActiveTextEditor(async (editor) => {
                if (editor) {
                    const config = vscode.workspace.getConfiguration('aiExplainer');
                    if (config.get('autoDetectOnOpen', false)) {
                        await this.analyzeDocument(editor.document);
                    }
                } else {
                    this.errorPanel.clear();
                }
            })
        );
    }

    private async execute() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor found');
            return;
        }

        await this.analyzeDocument(editor.document);
    }

    private async analyzeDocument(document: vscode.TextDocument) {
        const code = document.getText();

        if (!code || !code.trim()) {
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Window,
            title: "🔍 Detecting errors..."
        }, async () => {
            try {
                const result = await this.apiClient.detectErrors(code);
                
                if (result.errors && result.errors.length > 0) {
                    this.errorPanel.show(result.errors);
                    
                    const errorCount = result.errors.filter((e: CodeError) => e.severity === 'error').length;
                    const warningCount = result.errors.filter((e: CodeError) => e.severity === 'warning').length;
                    
                    vscode.window.showInformationMessage(
                        `Found ${errorCount} errors and ${warningCount} warnings`
                    );
                } else {
                    this.errorPanel.clear();
                    vscode.window.showInformationMessage('✅ No errors found');
                }
            } catch (error) {
                vscode.window.showErrorMessage(`Error detection failed: ${error}`);
            }
        });
    }
}