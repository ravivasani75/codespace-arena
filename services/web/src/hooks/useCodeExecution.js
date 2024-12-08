import { useState, useCallback } from 'react';
import { executionAPI } from '../services/api';

export const useCodeExecution = () => {
    const [output, setOutput] = useState('');
    const [error, setError] = useState('');
    const [isRunning, setIsRunning] = useState(false);
    const [stats, setStats] = useState(null);

    const executeCode = useCallback(async (code, language) => {
        setIsRunning(true);
        setOutput('');
        setError('');
        setStats(null);

        try {
            console.log('Executing code:', { code: code.substring(0, 50), language });
            const result = await executionAPI.executeCode(code, language);

            if (result.success) {
                setOutput(result.output);
                setStats({
                    executionTime: result.execution_time,
                    memoryUsage: result.memory_usage
                });
            } else {
                setError(result.error);
            }
        } catch (err) {
            console.error('Execution error:', err);
            setError(`Failed to execute: ${err.message}`);
        } finally {
            setIsRunning(false);
        }
    }, []);

    return {
        output,
        error,
        isRunning,
        stats,
        executeCode
    };
};
