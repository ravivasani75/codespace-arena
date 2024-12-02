class ExecutorException(Exception):
    """Base exception for executor service"""
    pass

class DockerConnectionError(ExecutorException):
    """Raised when Docker connection fails"""
    pass

class UnsupportedLanguageError(ExecutorException):
    """Raised when language is not supported"""
    pass

class ExecutionTimeoutError(ExecutorException):
    """Raised when execution exceeds timeout"""
    pass 

class ContainerError(ExecutorException):
    """Raised when container execution fails"""
    pass 
