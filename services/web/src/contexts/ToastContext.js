import React, { createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle, XCircle, Info, AlertCircle, X } from 'lucide-react';

const ToastContext = createContext();

export const useToast = () => {
    const context = useContext(ToastContext);
    if (!context) {
        throw new Error('useToast must be used within ToastProvider');
    }
    return context;
};

export const ToastProvider = ({ children }) => {
    const [toasts, setToasts] = useState([]);

    const addToast = useCallback((message, type = 'info', duration = 3000) => {
        const id = Date.now();
        const newToast = { id, message, type, duration };

        setToasts(prev => [...prev, newToast]);

        if (duration > 0) {
            setTimeout(() => {
                removeToast(id);
            }, duration);
        }

        return id;
    }, []);

    const removeToast = useCallback((id) => {
        setToasts(prev => prev.filter(toast => toast.id !== id));
    }, []);

    const toast = {
        success: (message, duration) => addToast(message, 'success', duration),
        error: (message, duration) => addToast(message, 'error', duration),
        info: (message, duration) => addToast(message, 'info', duration),
        warning: (message, duration) => addToast(message, 'warning', duration),
        remove: (id) => removeToast(id),
    };

    return (
        <ToastContext.Provider value={toast}>
            {children}
            <ToastContainer toasts={toasts} removeToast={removeToast} />
        </ToastContext.Provider>
    );
};

// Toast Container Component 
const ToastContainer = ({ toasts, removeToast }) => {
    return (
        <div className="fixed top-4 right-4 z-50 space-y-2">
            {toasts.map((toast, index) => (
                <Toast
                    key={toast.id}
                    {...toast}
                    onClose={() => removeToast(toast.id)}
                    style={{
                        animation: `slideIn 0.3s ease-out`,
                        animationDelay: `${index * 0.05}s`,
                        animationFillMode: 'both'
                    }}
                />
            ))}
        </div>
    );
};

// Individual Toast Component
const Toast = ({ id, message, type, onClose, style }) => {
    const icons = {
        success: CheckCircle,
        error: XCircle,
        info: Info,
        warning: AlertCircle,
    };

    const colors = {
        success: 'bg-green-500',
        error: 'bg-red-500',
        info: 'bg-blue-500',
        warning: 'bg-yellow-500',
    };

    const Icon = icons[type];

    return (
        <div
            className={`
        flex items-center gap-3 px-4 py-3 rounded-lg shadow-lg
        bg-gray-800 border border-gray-700
        transform transition-all duration-300 hover:scale-105
        min-w-[300px] max-w-[500px]
      `}
            style={style}
        >
            <div className={`${colors[type]} p-1 rounded-full`}>
                <Icon className="w-5 h-5 text-white" />
            </div>
            <p className="flex-1 text-sm text-gray-100 font-medium">{message}</p>
            <button
                onClick={onClose}
                className="p-1 hover:bg-gray-700 rounded transition-colors"
            >
                <X className="w-4 h-4 text-gray-400" />
            </button>
        </div>
    );
};
