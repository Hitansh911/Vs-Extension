import * as vscode from 'vscode';
import axios from 'axios';
import { ErrorHighlighter } from './views/ErrorHighlighter';
import { StatusBarManager } from './views/StatusBarManager';
import { visualizeCommand } from './commands/visualizeCommand';

let errorHighlighter: ErrorHighlighter;
let statusBar: StatusBarManager;

export function activate(context: vscode.ExtensionContext) {
    const outputChannel = vscode.window.createOutputChannel('AI Code Explainer');
    errorHighlighter = new ErrorHighlighter();
    statusBar = new StatusBarManager();
    const visualizeCmd = visualizeCommand(context);

context.subscriptions.push(visualizeCmd);
    
    outputChannel.appendLine('🚀 AI Code Explainer is now active!');
    outputChannel.appendLine('Ready to analyze code!');
    outputChannel.appendLine('');

    // ============ ANALYZE COMMAND ============
    const analyzeCmd = vscode.commands.registerCommand('ai-explainer.analyze', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('Please open a file first.');
            return;
        }

        const code = editor.document.getText();
        
        if (!code.trim()) {
            vscode.window.showWarningMessage('No code to analyze.');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "🔍 Analyzing code...",
            cancellable: false
        }, async () => {
            try {
                const config = vscode.workspace.getConfiguration('aiExplainer');
                const apiUrl = config.get<string>('apiUrl', 'http://localhost:8000');
                
                const response = await axios.post(`${apiUrl}/api/v1/code/analyze`, {
                    code: code,
                    language: 'python'
                });

                const result = response.data;
                
                outputChannel.clear();
                outputChannel.appendLine('╔═══════════════════════════════════════╗');
                outputChannel.appendLine('║         📊 CODE ANALYSIS             ║');
                outputChannel.appendLine('╚═══════════════════════════════════════╝');
                outputChannel.appendLine('');
                outputChannel.appendLine(`📊 Total Lines: ${result.analysis?.total_lines || 0}`);
                outputChannel.appendLine(`📝 Code Lines: ${result.analysis?.code_lines || 0}`);
                outputChannel.appendLine(`🔧 Functions: ${result.analysis?.functions?.length || 0}`);
                outputChannel.appendLine(`📦 Classes: ${result.analysis?.classes?.length || 0}`);
                
                if (result.errors?.length > 0) {
                    outputChannel.appendLine(`\n⚠️ Errors Found: ${result.errors.length}`);
                    errorHighlighter.highlightErrors(result.errors);
                }
                
                outputChannel.appendLine('\n✅ Analysis complete!');
                outputChannel.show();
                
                statusBar.updateStatus(`Analyzed ${result.analysis?.total_lines || 0} lines`);
                
            } catch (error: any) {
                handleError(error, 'analyze', outputChannel);
            }
        });
    });

    // ============ EXPLAIN COMMAND ============
    const explainCmd = vscode.commands.registerCommand('ai-explainer.explain', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('Please open a file first.');
            return;
        }

        const selection = editor.selection;
        const code = selection.isEmpty 
            ? editor.document.getText() 
            : editor.document.getText(selection);

        if (!code.trim()) {
            vscode.window.showWarningMessage('Please select some code to explain.');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "🤖 Explaining code in simple terms...",
            cancellable: false
        }, async () => {
            try {
                const config = vscode.workspace.getConfiguration('aiExplainer');
                const apiUrl = config.get<string>('apiUrl', 'http://localhost:8000');
                
                const response = await axios.post(`${apiUrl}/api/v1/code/explain`, {
                    code: code,
                    language: 'python'
                });

                const result = response.data;
                
                outputChannel.clear();

                // Title
                outputChannel.appendLine('╔══════════════════════════════════════════╗');
                outputChannel.appendLine('║     📚 CODE EXPLANATION MADE SIMPLE     ║');
                outputChannel.appendLine('╚══════════════════════════════════════════╝');
                outputChannel.appendLine('');

                // Quick Summary
                if (result.summary) {
                    outputChannel.appendLine('📋 QUICK SUMMARY:');
                    outputChannel.appendLine(result.summary);
                    outputChannel.appendLine('');
                }

                // Overview fallback
                if (!result.summary && result.overview) {
                    outputChannel.appendLine('📖 OVERVIEW:');
                    outputChannel.appendLine(result.overview);
                    outputChannel.appendLine('');
                }

                // Line by Line (new format)
                if (result.explanations && result.explanations.length > 0) {
                    outputChannel.appendLine('📝 LINE BY LINE EXPLANATION:');
                    outputChannel.appendLine('─'.repeat(50));
                    
                    result.explanations.forEach((exp: any) => {
                        outputChannel.appendLine('');
                        outputChannel.appendLine(`${exp.emoji || '▶'} LINE ${exp.line}: ${exp.code}`);
                        outputChannel.appendLine(`   📖 What it does: ${exp.what_it_does}`);
                        if (exp.simple_example) {
                            outputChannel.appendLine(`   💡 Easy example: ${exp.simple_example}`);
                        }
                    });

                    outputChannel.appendLine('');
                    outputChannel.appendLine('─'.repeat(50));
                }

                // Line by Line (old format fallback)
                if (!result.explanations && result.line_by_line && result.line_by_line.length > 0) {
                    outputChannel.appendLine('📝 LINE BY LINE EXPLANATION:');
                    outputChannel.appendLine('─'.repeat(50));

                    result.line_by_line.forEach((exp: any) => {
                        if (exp.code) {
                            outputChannel.appendLine('');
                            outputChannel.appendLine(`${exp.emoji || '▶'} Line ${exp.line}: ${exp.purpose}`);
                            outputChannel.appendLine(`   Code: ${exp.code}`);
                            outputChannel.appendLine(`   📖 ${exp.explanation}`);
                            if (exp.analogy) {
                                outputChannel.appendLine(`   💭 ${exp.analogy}`);
                            }
                        }
                    });
                    outputChannel.appendLine('');
                }

                // Key Concepts
                if (result.concepts_explained && result.concepts_explained.length > 0) {
                    outputChannel.appendLine('🎯 KEY CONCEPTS');
                    outputChannel.appendLine('─'.repeat(50));

                    result.concepts_explained.forEach((concept: any) => {
                        outputChannel.appendLine('');
                        outputChannel.appendLine(`📌 ${concept.concept}`);
                        outputChannel.appendLine(`   What: ${concept.what_it_is}`);
                        outputChannel.appendLine(`   Why:  ${concept.why_use_it}`);
                        if (concept.real_world_analogy) {
                            outputChannel.appendLine(`   💭 ${concept.real_world_analogy}`);
                        }
                        if (concept.beginner_tip) {
                            outputChannel.appendLine(`   💡 ${concept.beginner_tip}`);
                        }
                    });
                    outputChannel.appendLine('');
                }

                // Learning Tips
                if (result.learning_tips && result.learning_tips.length > 0) {
                    outputChannel.appendLine('💡 LEARNING TIPS');
                    outputChannel.appendLine('─'.repeat(50));
                    result.learning_tips.forEach((tip: string) => {
                        outputChannel.appendLine(`  ${tip}`);
                    });
                    outputChannel.appendLine('');
                }

                // Common Mistakes
                if (result.common_mistakes && result.common_mistakes.length > 0) {
                    outputChannel.appendLine('⚠️ POTENTIAL ISSUES');
                    outputChannel.appendLine('─'.repeat(50));
                    result.common_mistakes.forEach((mistake: string) => {
                        outputChannel.appendLine(`  ${mistake}`);
                    });
                    outputChannel.appendLine('');
                }

                outputChannel.appendLine('✅ End of explanation');
                outputChannel.show();
                statusBar.updateStatus('Code explained in simple terms ✅');
                
            } catch (error: any) {
                if (axios.isAxiosError(error)) {
                    let errorMessage = 'Failed to explain code. ';
                    if (error.code === 'ECONNREFUSED') {
                        errorMessage += 'Backend is not running! Start it with: python -m uvicorn app.main:app --reload';
                    } else if (error.response?.status === 404) {
                        errorMessage += 'The explanation endpoint was not found. Please restart the backend server.';
                    } else {
                        errorMessage += error.message;
                    }
                    outputChannel.clear();
                    outputChannel.appendLine('╔═══════════════════════════════════════╗');
                    outputChannel.appendLine('║            ❌ ERROR                  ║');
                    outputChannel.appendLine('╚═══════════════════════════════════════╝');
                    outputChannel.appendLine('');
                    outputChannel.appendLine(errorMessage);
                    outputChannel.show();
                    vscode.window.showErrorMessage(errorMessage);
                } else {
                    handleError(error, 'explain', outputChannel);
                }
            }
        });
    });

    // ============ DETECT ERRORS COMMAND ============
    const errorsCmd = vscode.commands.registerCommand('ai-explainer.detectErrors', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) return;

        const code = editor.document.getText();

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "🐛 Checking for errors...",
            cancellable: false
        }, async () => {
            try {
                const config = vscode.workspace.getConfiguration('aiExplainer');
                const apiUrl = config.get<string>('apiUrl', 'http://localhost:8000');
                
                const response = await axios.post(`${apiUrl}/api/v1/code/detect-errors`, {
                    code: code,
                    language: 'python'
                });

                const result = response.data;
                
                outputChannel.clear();
                
                if (result.errors?.length > 0) {
                    outputChannel.appendLine('╔═══════════════════════════════════════╗');
                    outputChannel.appendLine(`║   🐛 FOUND ${result.errors.length} ERROR(S)               ║`);
                    outputChannel.appendLine('╚═══════════════════════════════════════╝');
                    outputChannel.appendLine('');
                    
                    result.errors.forEach((error: any, index: number) => {
                        outputChannel.appendLine(`Error ${index + 1}:`);
                        outputChannel.appendLine(`  📍 Line ${error.line}`);
                        outputChannel.appendLine(`  ❌ ${error.message}`);
                        if (error.fix) {
                            outputChannel.appendLine(`  💡 Fix: ${error.fix}`);
                        }
                        outputChannel.appendLine(`  📝 Code: ${error.code || 'N/A'}`);
                        outputChannel.appendLine('');
                    });
                    
                    errorHighlighter.highlightErrors(result.errors);
                    statusBar.updateStatus(`${result.errors.length} errors found`, true);
                    
                    vscode.window.showErrorMessage(
                        `❌ Found ${result.errors.length} error(s)`,
                        'Show All',
                        'Go to First Error'
                    ).then(selection => {
                        if (selection === 'Show All') {
                            outputChannel.show();
                        } else if (selection === 'Go to First Error') {
                            const firstError = result.errors[0];
                            const position = new vscode.Position(firstError.line - 1, 0);
                            editor.selection = new vscode.Selection(position, position);
                            editor.revealRange(new vscode.Range(position, position));
                        }
                    });
                } else {
                    errorHighlighter.clear();
                    outputChannel.appendLine('╔═══════════════════════════════════════╗');
                    outputChannel.appendLine('║       ✅ NO ERRORS FOUND!            ║');
                    outputChannel.appendLine('╚═══════════════════════════════════════╝');
                    outputChannel.appendLine('');
                    outputChannel.appendLine('Your code looks good! 🎉');
                    vscode.window.showInformationMessage('✅ No errors found!');
                    statusBar.updateStatus('No errors ✅');
                }
                
            } catch (error: any) {
                handleError(error, 'detect errors', outputChannel);
            }
        });
    });

    // Register all commands
    context.subscriptions.push(
        analyzeCmd,
        explainCmd,
        errorsCmd,
        outputChannel,
        errorHighlighter,
        statusBar
    );
    
    vscode.window.showInformationMessage('🎉 AI Code Explainer is ready!');
}

function handleError(error: any, action: string, outputChannel: vscode.OutputChannel) {
    let message = `Failed to ${action}. `;
    
    if (axios.isAxiosError(error)) {
        if (error.code === 'ECONNREFUSED' || error.code === 'ERR_NETWORK') {
            message += '\n\n⚠️ Cannot connect to the AI backend server.';
            message += '\n\nPlease make sure:';
            message += '\n1. Open a terminal';
            message += '\n2. Run: cd backend';
            message += '\n3. Run: python -m uvicorn app.main:app --reload';
            message += '\n4. The server should be running at http://localhost:8000';
        } else if (error.response) {
            message += `Server returned: ${error.response.data?.detail || error.message}`;
        } else {
            message += error.message;
        }
    } else {
        message += error.message || 'Unknown error';
    }
    
    outputChannel.clear();
    outputChannel.appendLine('╔═══════════════════════════════════════╗');
    outputChannel.appendLine('║            ❌ ERROR                  ║');
    outputChannel.appendLine('╚═══════════════════════════════════════╝');
    outputChannel.appendLine('');
    outputChannel.appendLine(message);
    outputChannel.show();
    
    vscode.window.showErrorMessage(message, 'Show Details').then(selection => {
        if (selection === 'Show Details') {
            outputChannel.show();
        }
    });
}

export function deactivate() {
    if (errorHighlighter) {
        errorHighlighter.dispose();
    }
    if (statusBar) {
        statusBar.dispose();
    }
    console.log('AI Code Explainer deactivated');
}