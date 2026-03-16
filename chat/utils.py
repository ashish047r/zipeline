"""
Utility functions for the chat app
"""
import tiktoken


def count_tokens(text, model="gpt-4"):
    """
    Count the number of tokens in a given text string.
    
    Args:
        text: The text string to count tokens for
        model: The model name to use for tokenization (default: "gpt-4")
               Uses cl100k_base encoding which works for GPT-4, GPT-3.5, and Claude models
    
    Returns:
        int: The number of tokens in the text
    """
    try:
        # Use cl100k_base encoding which is compatible with GPT-4, GPT-3.5, and Claude
        encoding = tiktoken.get_encoding("cl100k_base")
        return len(encoding.encode(str(text)))
    except Exception as e:
        # Fallback: approximate token count (roughly 4 characters per token)
        # This is a conservative estimate
        return len(str(text)) // 4

