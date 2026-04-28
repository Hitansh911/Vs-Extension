import * as vscode from 'vscode';

export class ErrorPanel {
    private context: vscode.ExtensionContext;
    private diagnosticCollection: vscode.DiagnosticCollection;

    constructor(context: vscode.ExtensionContext) {
        this.context = context;
        this.diagnosticCollection = vscode.languages.createDiagnosticCollection('aiExplainer');
        context.subscriptions.push(this.diagnosticCollection);
    }

    public show(errors: any[]) {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            return;
        }

        const document = editor.document;
        const diagnostics: vscode.Diagnostic[] = [];

        for (const error of errors) {
            if (error.is_correct) {
                continue;
            }

            const line = Math.max(0, (error.line || 1) - 1);
            const range = new vscode.Range(line, 0, line, document.lineAt(line).text.length);

            const severity = error.severity === 'error' 
                ? vscode.DiagnosticSeverity.Error 
                : vscode.DiagnosticSeverity.Warning;

            const diagnostic = new vscode.Diagnostic(
                range,
                error.message,
                severity
            );

            diagnostic.source = 'AI Code Explainer';
            diagnostic.code = error.error_type || 'unknown';
            
            if (error.fix_suggestion) {
                diagnostic.relatedInformation = [
                    new vscode.DiagnosticRelatedInformation(
                        new vscode.Location(document.uri, range),
                        `💡 ${error.fix_suggestion}`
                    )
                ];
            }

            diagnostics.push(diagnostic);
        }

        this.diagnosticCollection.set(document.uri, diagnostics);

        vscode.window.showInformationMessage(
            `Found ${errors.filter(e => !e.is_correct).length} issues in your code`
        );
    }

    public clear() {
        this.diagnosticCollection.clear();
    }

    public dispose() {
        this.diagnosticCollection.clear();
        this.diagnosticCollection.dispose();
    }
}