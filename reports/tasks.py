"""
Tasks for executing scheduled reports and sending notifications
"""
import logging
import time
import requests
import json
from datetime import datetime
from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
from .models import ScheduledReport, ReportExecutionLog
from accounts.models import ZipelineApiKey

logger = logging.getLogger(__name__)

# Slack integration - you'll need to set up Slack webhook or bot token
try:
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False
    logger.warning("slack_sdk not installed. Slack notifications will not work.")


def send_test_email(report, recipient_email):
    """Send a test email with actual report content"""
    logger.info(f"Starting test email send for report {report.id} to {recipient_email}")
    
    # Validate recipient email
    if not recipient_email or not '@' in recipient_email:
        error_msg = f"Invalid recipient email: {recipient_email}"
        logger.error(error_msg)
        raise Exception(error_msg)
    
    # Generate actual report content
    try:
        logger.info(f"Generating report content for {report.report_name}")
        audit_result = execute_audit_function(report.report_name, report.user, report.delivery_method, report.user_prompt)
        
        if not audit_result['success']:
            error_msg = f"Failed to generate report: {audit_result.get('error', 'Unknown error')}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        report_content = audit_result['content']
        logger.info(f"Report content generated successfully. Length: {len(report_content)} characters")
    except Exception as e:
        logger.error(f"Error generating test report: {str(e)}", exc_info=True)
        raise Exception(f"Failed to generate report content: {str(e)}")
    
    # Send the actual report via email to the specified recipient
    subject = f"[TEST] {report.subject or f'{report.report_name} Report'}"
    message = report.message or ""
    
    logger.info(f"Preparing to send email. Subject: {subject}, Recipient: {recipient_email}")
    
    # Check if content is HTML (contains HTML tags)
    import re
    from django.utils.html import strip_tags
    
    is_html = bool(re.search(r'<[^>]+>', report_content))
    
    if is_html:
        # Send as HTML email using EmailMultiAlternatives for proper HTML support
        if message:
            # Wrap message and content in HTML
            html_message = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
            </head>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 0;">
                <div style="margin-bottom: 20px; padding: 15px; background-color: #f5f5f5; border-radius: 5px;">
                    <p style="margin: 0; white-space: pre-wrap;">{message}</p>
                </div>
                {report_content}
            </body>
            </html>
            """
        else:
            # Ensure HTML content is properly wrapped
            if not report_content.strip().startswith('<!DOCTYPE') and not report_content.strip().startswith('<html'):
                html_message = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                </head>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 0;">
                    {report_content}
                </body>
                </html>
                """
            else:
                html_message = report_content
        
        # Create plain text version for email clients that don't support HTML
        plain_message = message + "\n\n" + report_content if message else report_content
        # Strip HTML tags for plain text version
        plain_message = strip_tags(plain_message)
        plain_message = re.sub(r'\s+', ' ', plain_message)  # Clean up extra whitespace
        plain_message = plain_message.strip()
        
        # Use EmailMultiAlternatives for proper HTML email support
        try:
            from_email = settings.DEFAULT_FROM_EMAIL
            if not from_email:
                raise Exception("DEFAULT_FROM_EMAIL is not configured in settings")
            
            logger.info(f"Sending HTML email from {from_email} to {recipient_email}")
            email = EmailMultiAlternatives(
                subject,
                plain_message,
                from_email,
                [recipient_email],  # Use test recipient
            )
            email.attach_alternative(html_message, "text/html")
            email.send(fail_silently=False)
            logger.info(f"Test email sent successfully to {recipient_email}")
        except Exception as e:
            logger.error(f"Error sending HTML email: {str(e)}", exc_info=True)
            raise Exception(f"Failed to send email: {str(e)}")
    else:
        # Send as plain text email
        try:
            from_email = settings.DEFAULT_FROM_EMAIL
            if not from_email:
                raise Exception("DEFAULT_FROM_EMAIL is not configured in settings")
            
            full_message = f"{message}\n\n{report_content}" if message else report_content
            
            logger.info(f"Sending plain text email from {from_email} to {recipient_email}")
            send_mail(
                subject,
                full_message,
                from_email,
                [recipient_email],  # Use test recipient
                fail_silently=False,
            )
            logger.info(f"Test email sent successfully to {recipient_email}")
        except Exception as e:
            logger.error(f"Error sending plain text email: {str(e)}", exc_info=True)
            raise Exception(f"Failed to send email: {str(e)}")


def send_test_slack_message(report, channel):
    """Send a test Slack message with actual report content"""
    if not SLACK_AVAILABLE:
        raise Exception("Slack SDK not installed. Please install slack-sdk package.")
    
    # Generate actual report content
    try:
        audit_result = execute_audit_function(report.report_name, report.user, report.delivery_method, report.user_prompt)
        
        if not audit_result['success']:
            raise Exception(f"Failed to generate report: {audit_result.get('error', 'Unknown error')}")
        
        report_content = audit_result['content']
    except Exception as e:
        logger.error(f"Error generating test report: {str(e)}")
        raise Exception(f"Failed to generate report content: {str(e)}")
    
    # Send the actual report via Slack
    send_report_slack(report, report_content)


def send_report_email(report, report_content):
    """Send the actual report via email"""
    recipients = report.get_recipients_list()
    if not recipients:
        logger.warning(f"No recipients configured for report {report.id}")
        return
    
    subject = report.subject or f"{report.report_name} Report"
    message = report.message or ""
    
    # Check if content is HTML (contains HTML tags)
    import re
    from django.utils.html import strip_tags
    
    is_html = bool(re.search(r'<[^>]+>', report_content))
    logger.info(f"Sending report email - HTML detected: {is_html}, Content length: {len(report_content)}")
    
    if is_html:
        # Send as HTML email using EmailMultiAlternatives for proper HTML support
        if message:
            # Wrap message and content in HTML
            html_message = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
            </head>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 0;">
                <div style="margin-bottom: 20px; padding: 15px; background-color: #f5f5f5; border-radius: 5px;">
                    <p style="margin: 0; white-space: pre-wrap;">{message}</p>
                </div>
                {report_content}
            </body>
            </html>
            """
        else:
            # Ensure HTML content is properly wrapped
            if not report_content.strip().startswith('<!DOCTYPE') and not report_content.strip().startswith('<html'):
                html_message = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                </head>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 0;">
                    {report_content}
                </body>
                </html>
                """
            else:
                html_message = report_content
        
        # Create plain text version for email clients that don't support HTML
        plain_message = message + "\n\n" + report_content if message else report_content
        # Strip HTML tags for plain text version
        plain_message = strip_tags(plain_message)
        plain_message = re.sub(r'\s+', ' ', plain_message)  # Clean up extra whitespace
        plain_message = plain_message.strip()
        
        # Use EmailMultiAlternatives for proper HTML email support
        email = EmailMultiAlternatives(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL,
            recipients,
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)
    else:
        # Send as plain text email
        full_message = f"{message}\n\n{report_content}" if message else report_content
        
        send_mail(
            subject,
            full_message,
            settings.DEFAULT_FROM_EMAIL,
            recipients,
            fail_silently=False,
        )


def send_report_slack(report, report_content):
    """Send the actual report via Slack"""
    if not SLACK_AVAILABLE:
        logger.error("Slack SDK not available")
        return
    
    # Get Slack integration for the report's user
    from slack.models import SlackIntegration
    try:
        slack_integration = SlackIntegration.objects.get(user=report.user)
        slack_token = slack_integration.access_token
    except SlackIntegration.DoesNotExist:
        logger.error(f"Slack integration not found for user {report.user.username}")
        return
    
    client = WebClient(token=slack_token)
    message = report.message or ""
    full_message = f"{message}\n\n{report_content}" if message else report_content
    
    try:
        # Try to join the channel first (if it's a public channel)
        try:
            client.conversations_join(channel=report.channel)
        except:
            pass  # Channel might be private or already joined
        
        client.chat_postMessage(
            channel=report.channel,
            text=full_message
        )
    except SlackApiError as e:
        logger.error(f"Slack API error: {e.response['error']}")
        raise


def execute_audit_function(report_name, user, delivery_method=None, user_prompt=None):
    """
    Execute the appropriate audit function based on report name.
    This is where you'll integrate your actual audit functions.
    """
    start_time = time.time()
    
    try:
        # Use a single common audit function for all reports
        result = run_mcp_audit(user, report_name, delivery_method, user_prompt)
        
        execution_time = time.time() - start_time
        return {
            'success': True,
            'content': result,
            'execution_time': execution_time
        }
    except Exception as e:
        execution_time = time.time() - start_time
        logger.error(f"Error executing audit function {report_name}: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'execution_time': execution_time
        }


def build_mcp_message(delivery_method, user_prompt, thread_id):
    """
    Build a common MCP message for all reports.
    Combines the user-provided prompt (if any) with standardized
    channel-specific instructions for email or Slack delivery.
    """
    base_prompt = (user_prompt or "").strip()

    if delivery_method == 'email':
        channel_instructions = (
            "The report must be written in a clear, professional, and "
            "email-friendly manner, with well-defined sections and bullet points to ensure readability. "
            "Deliver the output as properly formatted HTML that renders correctly across email clients. "
            "The content should be ready for direct delivery to the user’s inbox, with no additional commentary, "
            "explanations, or extraneous text. Just before the report footer, add a button with the link "
            f"https://mcp.zipeline.com/chat/c/{thread_id} and label it \"Continue Chat on Zipeline MCP\". "
            "Lastly, do not add any quotes (single or double) at the start or end of the response."
        )
    elif delivery_method == 'slack':
        channel_instructions = (
            "The report should be written in a clear, professional, and Slack-friendly format, using:\n"
            "- Clear section headers\n"
            "- Bullet points\n"
            "- A concise, scannable structure for easy reading in Slack\n\n"
            "Do not use HTML. Use proper Slack markdown only (e.g., *bold text*, bullet points, and spacing).\n\n"
            "The message should be ready to post directly into a Slack channel, with:\n"
            "- No additional commentary or explanations\n"
            "- No extraneous or meta text\n\n"
            "Just before the report footer, include a clearly visible call-to-action link:\n"
            f"Continue Chat on Zipeline MCP: https://mcp.zipeline.com/chat/c/{thread_id} \n\n"
            "Do not add single or double quotes at the beginning or end of the response."
        )
    else:
        # Fallback if delivery method is not explicitly email or slack
        channel_instructions = (
            "Provide a detailed performance and optimization audit for the connected advertising account(s) "
            "covering roughly the past 30 days, written in a clear, professional format that is easy to read."
        )

    if base_prompt:
        return f"{base_prompt}\n\n{channel_instructions}"
    return channel_instructions


def run_mcp_audit(user, report_name, delivery_method=None, user_prompt=None):
    """
    Generic MCP Audit function for all scheduled reports.
    Connects to MCP server streaming endpoint and retrieves full audit report.
    
    Args:
        user: User object for API key lookup
        report_name: Name of the scheduled report (used for logging / type)
        delivery_method: 'email' or 'slack' - used to customize the message sent to MCP server
        user_prompt: Optional user-provided prompt/instructions
    """
    try:
        # Get user's API key
        try:
            zp_obj = ZipelineApiKey.objects.get(user=user)
            api_key = zp_obj.api_key
        except ZipelineApiKey.DoesNotExist:
            raise Exception(f"API key not found for user {user.username}. Please ensure user has an API key.")
        
        # Step 1: Create a session/thread first
        session_create_url = "https://mcp-backend.zipeline.com/api/chat/sessions/create/"
        session_headers = {
            "X-API-KEY": api_key
        }
        
        logger.info(f"Creating session for Google Ads audit for user {user.username}")
        
        try:
            session_response = requests.get(
                session_create_url,
                headers=session_headers,
                timeout=30
            )
            
            if session_response.status_code != 200 and session_response.status_code != 201:
                error_msg = f"Failed to create session: {session_response.status_code} - {session_response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            session_data = session_response.json()
            thread_id = session_data.get("thread_id")
            
            if not thread_id:
                raise Exception("thread_id not found in session creation response")
            
            logger.info(f"Session created successfully. Thread ID: {thread_id}")
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Error creating session: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        except (KeyError, json.JSONDecodeError) as e:
            error_msg = f"Error parsing session response: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Step 2: Send request to stream endpoint with thread_id
        mcp_server_url = "https://mcp-server.zipeline.com/stream"

        # Build a common message for all reports (user prompt + channel-specific instructions)
        message = build_mcp_message(delivery_method, user_prompt, thread_id)

        # Decide a generic type for the MCP server based on report_name
        payload_type = report_name or "generic_audit"

        # Prepare request payload with thread_id
        payload = {
            "message": message,
            "type": payload_type,
            "session_id": thread_id
        }
        
        logger.info(f"Using delivery method: {delivery_method or 'default'} for message customization")
        
        # Prepare headers
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json",
            "Accept": "text/event-stream"  # Accept SSE format
        }
        
        logger.info(f"Sending audit request to MCP server for user {user.username} with thread_id: {thread_id} and report_name: {report_name}")
        
        # Send POST request to MCP server with streaming enabled
        # Use a longer timeout and connection timeout to handle slow responses
        try:
            response = requests.post(
                mcp_server_url,
                json=payload,
                headers=headers,
                stream=True,  # Enable streaming
                timeout=(30, 1800),  # (connect timeout, read timeout) - 30s to connect, 30min to read
            )
        except requests.exceptions.Timeout as timeout_error:
            error_msg = f"Request to MCP server timed out: {str(timeout_error)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        except requests.exceptions.ConnectionError as conn_error:
            error_msg = f"Connection error to MCP server: {str(conn_error)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Check response status
        if response.status_code != 200:
            error_msg = f"MCP server returned status {response.status_code}: {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Collect all streaming chunks - wait for complete response
        # Filter out thinking events and extract only text values
        logger.info(f"Receiving streaming response from MCP server for user {user.username}")
        full_content = ""
        is_sse_format = False
        text_parts = []  # Store only text values (thinking events filtered out)
        lines_processed = 0
        thinking_events_count = 0
        
        stream_ended = False
        try:
            # Use iter_lines to handle SSE format properly
            # This method waits for the complete stream, including delays when server is "thinking"
            for raw_line in response.iter_lines(decode_unicode=False, chunk_size=8192):
                lines_processed += 1
                if raw_line:
                    try:
                        line = raw_line.decode('utf-8')
                    except UnicodeDecodeError:
                        line = raw_line.decode('utf-8', errors='ignore')
                    
                    # Check if it's SSE format (starts with "data: ")
                    if line.startswith("data: "):
                        is_sse_format = True
                        # Extract data after "data: "
                        chunk_data = line[6:]  # Remove "data: " prefix
                        
                        # Try to parse as JSON
                        try:
                            event_data = json.loads(chunk_data)
                            
                            # Skip thinking events completely
                            if event_data.get("event_type") == "thinking":
                                thinking_events_count += 1
                                # Log progress every 50 thinking events
                                if thinking_events_count % 50 == 0:
                                    logger.info(f"Received {thinking_events_count} thinking events - server is processing...")
                                continue
                            
                            # Extract text from events that have text field
                            if "text" in event_data:
                                text_value = event_data.get("text", "")
                                if text_value:  # Only add non-empty text
                                    text_parts.append(text_value)
                                    logger.info(f"✓ Extracted text: {len(text_value)} characters (total text parts: {len(text_parts)})")
                            
                            # Log other event types for debugging (but don't include them)
                            elif event_data.get("event_type"):
                                logger.debug(f"Event type '{event_data.get('event_type')}' has no text field, skipping")
                        
                        except json.JSONDecodeError:
                            # Not JSON, might be plain text - include it
                            if chunk_data and chunk_data.strip() != "[DONE]":
                                text_parts.append(chunk_data)
                                logger.debug(f"Non-JSON data included: {len(chunk_data)} characters")
                    
                    elif line.startswith("event:") or line.startswith("id:") or line.startswith("retry:"):
                        # Skip SSE metadata lines
                        is_sse_format = True
                        continue
                    elif line.strip() == "[DONE]" or line.strip() == "data: [DONE]":
                        # Server indicates stream is complete
                        logger.info("Received [DONE] signal from server")
                        stream_ended = True
                        break
                    elif line.strip() and not is_sse_format:
                        # Plain text chunk (not SSE format) - include it
                        text_parts.append(line)
                else:
                    # Empty line in SSE format (separator)
                    continue
        except requests.exceptions.ChunkedEncodingError as chunk_error:
            logger.warning(f"Chunked encoding error during stream iteration: {str(chunk_error)}")
            logger.info("This might be normal if server closed connection - will try to read remaining data")
        except Exception as stream_error:
            logger.warning(f"Error during stream iteration: {str(stream_error)}")
            logger.info("Will attempt to read any remaining buffered data")
        
        # Combine all text parts into final content
        full_content = "".join(text_parts)
        
        logger.info(f"Processed {lines_processed} lines from stream")
        logger.info(f"Found {thinking_events_count} thinking events (filtered out)")
        logger.info(f"Extracted {len(text_parts)} text parts")
        
        # If we got thinking events but no text, the server is still processing
        # The stream might have ended but server is still working - continue reading
        if thinking_events_count > 0 and len(text_parts) == 0 and not stream_ended:
            logger.warning(f"Received {thinking_events_count} thinking events but no text yet - server is still processing")
            logger.info("Stream iteration ended, but continuing to wait for text content...")
            
            # Continue reading from the stream with longer waits
            import time as time_module
            max_wait_iterations = 120  # Wait up to 10 minutes (120 * 5 seconds)
            wait_interval = 5  # Wait 5 seconds between checks
            
            for iteration in range(max_wait_iterations):
                time_module.sleep(wait_interval)
                
                # Try to read more data from the stream
                try:
                    if hasattr(response, 'raw') and response.raw and not response.raw.closed:
                        # Try to read any new data
                        new_data = b""
                        for _ in range(10):  # Try reading multiple times
                            try:
                                chunk = response.raw.read(8192)
                                if not chunk:
                                    break
                                new_data += chunk
                            except (OSError, AttributeError, ConnectionError):
                                break
                        
                        if new_data:
                            decoded = new_data.decode('utf-8', errors='ignore')
                            # Process new lines
                            for line in decoded.split('\n'):
                                if line.startswith("data: "):
                                    chunk_data = line[6:]
                                    try:
                                        event_data = json.loads(chunk_data)
                                        if event_data.get("event_type") == "thinking":
                                            thinking_events_count += 1
                                            if thinking_events_count % 50 == 0:
                                                logger.info(f"Still processing... ({thinking_events_count} thinking events)")
                                            continue
                                        if "text" in event_data:
                                            text_value = event_data.get("text", "")
                                            if text_value:
                                                text_parts.append(text_value)
                                                logger.info(f"✓ Received text after waiting: {len(text_value)} characters (total: {len(text_parts)} parts)")
                                                full_content = "".join(text_parts)
                                    except json.JSONDecodeError:
                                        if chunk_data and chunk_data.strip() != "[DONE]":
                                            text_parts.append(chunk_data)
                                            full_content = "".join(text_parts)
                            
                            # If we got text, continue reading but don't break yet (might be more)
                            if len(text_parts) > 0:
                                logger.info(f"Text content started arriving after {iteration * wait_interval} seconds")
                        else:
                            # No new data, check if connection is still open
                            if response.raw.closed:
                                logger.warning("Connection closed by server")
                                break
                except Exception as e:
                    logger.debug(f"Error reading during wait: {str(e)}")
                
                # Log progress every 30 seconds
                if iteration % 6 == 0 and iteration > 0:
                    elapsed = iteration * wait_interval
                    logger.info(f"Still waiting for text content... ({elapsed} seconds elapsed, {thinking_events_count} thinking events)")
                
                # If we have text content, we can break (but give it a few more iterations to get complete response)
                if len(text_parts) > 0 and iteration > 2:
                    logger.info("Text content received, waiting a bit more for complete response...")
                    time_module.sleep(10)  # Wait 10 more seconds for any remaining content
                    break
            
            # Rebuild full content after waiting
            full_content = "".join(text_parts)
            
            # If still no text after waiting
            if len(text_parts) == 0:
                error_msg = (
                    f"Stream ended with no content: Received {thinking_events_count} thinking events "
                    f"but no text content after {max_wait_iterations * wait_interval} seconds of waiting. "
                    f"The server may still be processing, or the connection closed prematurely."
                )
                logger.error(error_msg)
                raise Exception(error_msg)
        
        # Check if we got any content
        if not full_content or len(full_content.strip()) == 0:
            error_details = f"Lines processed: {lines_processed}, Thinking events: {thinking_events_count}, Text parts: {len(text_parts)}"
            logger.error(f"No content received from streaming response. {error_details}")
            
            # Check response status and headers for clues
            logger.error(f"Response status: {response.status_code}")
            logger.error(f"Response headers: {dict(response.headers)}")
            
            # If we processed lines but got no text, it might be all thinking events
            if lines_processed > 0 and thinking_events_count > 0 and len(text_parts) == 0:
                raise Exception(f"Stream ended prematurely - received {thinking_events_count} thinking events but no text content. Server may have stopped responding or request timed out.")
            elif lines_processed == 0:
                raise Exception("Stream ended with no content: Response ended prematurely - no data received from server")
            else:
                raise Exception(f"Stream ended with no content: Response ended prematurely. {error_details}")
        
        logger.info(f"Successfully received complete streaming response for user {user.username}")
        logger.info(f"Total text parts extracted: {len(text_parts)}")
        logger.info(f"Response length: {len(full_content)} characters")
        logger.info(f"SSE format detected: {is_sse_format}")
        logger.info(f"Thinking events filtered out")
        
        # Try to parse as JSON if possible
        report_content = full_content
        try:
            # Try to parse the full content as JSON
            parsed_json = json.loads(full_content)
            if isinstance(parsed_json, dict):
                report_content = json.dumps(parsed_json, indent=2)
        except json.JSONDecodeError:
            # Not JSON, use as-is
            pass
        
        # Strip out <ui_component> tags if present
        # Extract only the inner HTML content
        import re
        if '<ui_component>' in report_content or '</ui_component>' in report_content:
            # Remove opening and closing ui_component tags, keeping the inner content
            report_content = re.sub(r'<ui_component[^>]*>', '', report_content, flags=re.IGNORECASE)
            report_content = re.sub(r'</ui_component>', '', report_content, flags=re.IGNORECASE)
            logger.info("Stripped <ui_component> tags from response")
        
        # Print the full response (as requested)
        print(f"\nScheduled Report Response for {user.username} (report: {report_name}):")
        print("=" * 80)
        print(report_content)
        print("=" * 80)
        print(f"\nTotal response length: {len(report_content)} characters\n")
        
        return report_content
    
    except requests.exceptions.Timeout:
        error_msg = f"Request to MCP server timed out for user {user.username}"
        logger.error(error_msg)
        raise Exception(error_msg)
    except requests.exceptions.RequestException as e:
        error_msg = f"Error connecting to MCP server: {str(e)}"
        logger.error(error_msg)
        raise Exception(error_msg)
    except Exception as e:
        error_msg = f"Error in google_audit: {str(e)}"
        logger.error(error_msg)
        raise Exception(error_msg)


def facebook_audit(user, delivery_method=None, user_prompt=None):
    """
    Facebook Ads Account Audit function.
    Connects to MCP server streaming endpoint and retrieves full audit report.
    
    Args:
        user: User object for API key lookup
        delivery_method: 'email' or 'slack' - used to customize the message sent to MCP server
    """
    try:
        # Get user's API key
        try:
            zp_obj = ZipelineApiKey.objects.get(user=user)
            api_key = zp_obj.api_key
        except ZipelineApiKey.DoesNotExist:
            raise Exception(f"API key not found for user {user.username}. Please ensure user has an API key.")
        
        # Step 1: Create a session/thread first
        session_create_url = "https://mcp-backend.zipeline.com/api/chat/sessions/create/"
        session_headers = {
            "X-API-KEY": api_key
        }
        
        logger.info(f"Creating session for Facebook Ads audit for user {user.username}")
        
        try:
            session_response = requests.get(
                session_create_url,
                headers=session_headers,
                timeout=30
            )
            
            if session_response.status_code != 200 and session_response.status_code != 201:
                error_msg = f"Failed to create session: {session_response.status_code} - {session_response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            session_data = session_response.json()
            thread_id = session_data.get("thread_id")
            
            if not thread_id:
                raise Exception("thread_id not found in session creation response")
            
            logger.info(f"Session created successfully. Thread ID: {thread_id}")
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Error creating session: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        except (KeyError, json.JSONDecodeError) as e:
            error_msg = f"Error parsing session response: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Step 2: Send request to stream endpoint with thread_id
        mcp_server_url = "https://mcp-server.zipeline.com/stream"

        # Build a common message for all reports (user prompt + channel-specific instructions)
        message = build_mcp_message(delivery_method, user_prompt, thread_id)
        
        # Prepare request payload with thread_id
        payload = {
            "message": message,
            "type": "facebook_ads_audit",
            "session_id": thread_id
        }
        
        logger.info(f"Using delivery method: {delivery_method or 'default'} for message customization")
        
        # Prepare headers
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json",
            "Accept": "text/event-stream"  # Accept SSE format
        }
        
        logger.info(f"Sending Facebook Ads audit request to MCP server for user {user.username} with thread_id: {thread_id}")
        
        # Send POST request to MCP server with streaming enabled
        # Use a longer timeout and connection timeout to handle slow responses
        try:
            response = requests.post(
                mcp_server_url,
                json=payload,
                headers=headers,
                stream=True,  # Enable streaming
                timeout=(30, 1800),  # (connect timeout, read timeout) - 30s to connect, 30min to read
            )
        except requests.exceptions.Timeout as timeout_error:
            error_msg = f"Request to MCP server timed out: {str(timeout_error)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        except requests.exceptions.ConnectionError as conn_error:
            error_msg = f"Connection error to MCP server: {str(conn_error)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Check response status
        if response.status_code != 200:
            error_msg = f"MCP server returned status {response.status_code}: {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Collect all streaming chunks - wait for complete response
        # Filter out thinking events and extract only text values
        logger.info(f"Receiving streaming response from MCP server for user {user.username}")
        full_content = ""
        is_sse_format = False
        text_parts = []  # Store only text values (thinking events filtered out)
        lines_processed = 0
        thinking_events_count = 0
        
        stream_ended = False
        try:
            # Use iter_lines to handle SSE format properly
            # This method waits for the complete stream, including delays when server is "thinking"
            for raw_line in response.iter_lines(decode_unicode=False, chunk_size=8192):
                lines_processed += 1
                if raw_line:
                    try:
                        line = raw_line.decode('utf-8')
                    except UnicodeDecodeError:
                        line = raw_line.decode('utf-8', errors='ignore')
                    
                    # Check if it's SSE format (starts with "data: ")
                    if line.startswith("data: "):
                        is_sse_format = True
                        # Extract data after "data: "
                        chunk_data = line[6:]  # Remove "data: " prefix
                        
                        # Try to parse as JSON
                        try:
                            event_data = json.loads(chunk_data)
                            
                            # Skip thinking events completely
                            if event_data.get("event_type") == "thinking":
                                thinking_events_count += 1
                                # Log progress every 50 thinking events
                                if thinking_events_count % 50 == 0:
                                    logger.info(f"Received {thinking_events_count} thinking events - server is processing...")
                                continue
                            
                            # Extract text from events that have text field
                            if "text" in event_data:
                                text_value = event_data.get("text", "")
                                if text_value:  # Only add non-empty text
                                    text_parts.append(text_value)
                                    logger.info(f"✓ Extracted text: {len(text_value)} characters (total text parts: {len(text_parts)})")
                            
                            # Log other event types for debugging (but don't include them)
                            elif event_data.get("event_type"):
                                logger.debug(f"Event type '{event_data.get('event_type')}' has no text field, skipping")
                        
                        except json.JSONDecodeError:
                            # Not JSON, might be plain text - include it
                            if chunk_data and chunk_data.strip() != "[DONE]":
                                text_parts.append(chunk_data)
                                logger.debug(f"Non-JSON data included: {len(chunk_data)} characters")
                    
                    elif line.startswith("event:") or line.startswith("id:") or line.startswith("retry:"):
                        # Skip SSE metadata lines
                        is_sse_format = True
                        continue
                    elif line.strip() == "[DONE]" or line.strip() == "data: [DONE]":
                        # Server indicates stream is complete
                        logger.info("Received [DONE] signal from server")
                        stream_ended = True
                        break
                    elif line.strip() and not is_sse_format:
                        # Plain text chunk (not SSE format) - include it
                        text_parts.append(line)
                else:
                    # Empty line in SSE format (separator)
                    continue
        except requests.exceptions.ChunkedEncodingError as chunk_error:
            logger.warning(f"Chunked encoding error during stream iteration: {str(chunk_error)}")
            logger.info("This might be normal if server closed connection - will try to read remaining data")
        except Exception as stream_error:
            logger.warning(f"Error during stream iteration: {str(stream_error)}")
            logger.info("Will attempt to read any remaining buffered data")
        
        # Combine all text parts into final content
        full_content = "".join(text_parts)
        
        logger.info(f"Processed {lines_processed} lines from stream")
        logger.info(f"Found {thinking_events_count} thinking events (filtered out)")
        logger.info(f"Extracted {len(text_parts)} text parts")
        
        # If we got thinking events but no text, the server is still processing
        # The stream might have ended but server is still working - continue reading
        if thinking_events_count > 0 and len(text_parts) == 0 and not stream_ended:
            logger.warning(f"Received {thinking_events_count} thinking events but no text yet - server is still processing")
            logger.info("Stream iteration ended, but continuing to wait for text content...")
            
            # Continue reading from the stream with longer waits
            import time as time_module
            max_wait_iterations = 120  # Wait up to 10 minutes (120 * 5 seconds)
            wait_interval = 5  # Wait 5 seconds between checks
            
            for iteration in range(max_wait_iterations):
                time_module.sleep(wait_interval)
                
                # Try to read more data from the stream
                try:
                    if hasattr(response, 'raw') and response.raw and not response.raw.closed:
                        # Try to read any new data
                        new_data = b""
                        for _ in range(10):  # Try reading multiple times
                            try:
                                chunk = response.raw.read(8192)
                                if not chunk:
                                    break
                                new_data += chunk
                            except (OSError, AttributeError, ConnectionError):
                                break
                        
                        if new_data:
                            decoded = new_data.decode('utf-8', errors='ignore')
                            # Process new lines
                            for line in decoded.split('\n'):
                                if line.startswith("data: "):
                                    chunk_data = line[6:]
                                    try:
                                        event_data = json.loads(chunk_data)
                                        if event_data.get("event_type") == "thinking":
                                            thinking_events_count += 1
                                            if thinking_events_count % 50 == 0:
                                                logger.info(f"Still processing... ({thinking_events_count} thinking events)")
                                            continue
                                        if "text" in event_data:
                                            text_value = event_data.get("text", "")
                                            if text_value:
                                                text_parts.append(text_value)
                                                logger.info(f"✓ Received text after waiting: {len(text_value)} characters (total: {len(text_parts)} parts)")
                                                full_content = "".join(text_parts)
                                    except json.JSONDecodeError:
                                        if chunk_data and chunk_data.strip() != "[DONE]":
                                            text_parts.append(chunk_data)
                                            full_content = "".join(text_parts)
                            
                            # If we got text, continue reading but don't break yet (might be more)
                            if len(text_parts) > 0:
                                logger.info(f"Text content started arriving after {iteration * wait_interval} seconds")
                        else:
                            # No new data, check if connection is still open
                            if response.raw.closed:
                                logger.warning("Connection closed by server")
                                break
                except Exception as e:
                    logger.debug(f"Error reading during wait: {str(e)}")
                
                # Log progress every 30 seconds
                if iteration % 6 == 0 and iteration > 0:
                    elapsed = iteration * wait_interval
                    logger.info(f"Still waiting for text content... ({elapsed} seconds elapsed, {thinking_events_count} thinking events)")
                
                # If we have text content, we can break (but give it a few more iterations to get complete response)
                if len(text_parts) > 0 and iteration > 2:
                    logger.info("Text content received, waiting a bit more for complete response...")
                    time_module.sleep(10)  # Wait 10 more seconds for any remaining content
                    break
            
            # Rebuild full content after waiting
            full_content = "".join(text_parts)
            
            # If still no text after waiting
            if len(text_parts) == 0:
                error_msg = (
                    f"Stream ended with no content: Received {thinking_events_count} thinking events "
                    f"but no text content after {max_wait_iterations * wait_interval} seconds of waiting. "
                    f"The server may still be processing, or the connection closed prematurely."
                )
                logger.error(error_msg)
                raise Exception(error_msg)
        
        # Check if we got any content
        if not full_content or len(full_content.strip()) == 0:
            error_details = f"Lines processed: {lines_processed}, Thinking events: {thinking_events_count}, Text parts: {len(text_parts)}"
            logger.error(f"No content received from streaming response. {error_details}")
            
            # Check response status and headers for clues
            logger.error(f"Response status: {response.status_code}")
            logger.error(f"Response headers: {dict(response.headers)}")
            
            # If we processed lines but got no text, it might be all thinking events
            if lines_processed > 0 and thinking_events_count > 0 and len(text_parts) == 0:
                raise Exception(f"Stream ended prematurely - received {thinking_events_count} thinking events but no text content. Server may have stopped responding or request timed out.")
            elif lines_processed == 0:
                raise Exception("Stream ended with no content: Response ended prematurely - no data received from server")
            else:
                raise Exception(f"Stream ended with no content: Response ended prematurely. {error_details}")
        
        logger.info(f"Successfully received complete streaming response for user {user.username}")
        logger.info(f"Total text parts extracted: {len(text_parts)}")
        logger.info(f"Response length: {len(full_content)} characters")
        logger.info(f"SSE format detected: {is_sse_format}")
        logger.info(f"Thinking events filtered out")
        
        # Try to parse as JSON if possible
        report_content = full_content
        try:
            # Try to parse the full content as JSON
            parsed_json = json.loads(full_content)
            if isinstance(parsed_json, dict):
                report_content = json.dumps(parsed_json, indent=2)
        except json.JSONDecodeError:
            # Not JSON, use as-is
            pass
        
        # Strip out <ui_component> tags if present
        # Extract only the inner HTML content
        import re
        if '<ui_component>' in report_content or '</ui_component>' in report_content:
            # Remove opening and closing ui_component tags, keeping the inner content
            report_content = re.sub(r'<ui_component[^>]*>', '', report_content, flags=re.IGNORECASE)
            report_content = re.sub(r'</ui_component>', '', report_content, flags=re.IGNORECASE)
            logger.info("Stripped <ui_component> tags from response")
        
        # Print the full response (as requested)
        print(f"\nFacebook Ads Audit Response for {user.username}:")
        print("=" * 80)
        print(report_content)
        print("=" * 80)
        print(f"\nTotal response length: {len(report_content)} characters\n")
        
        return report_content
    
    except requests.exceptions.Timeout:
        error_msg = f"Request to MCP server timed out for user {user.username}"
        logger.error(error_msg)
        raise Exception(error_msg)
    except requests.exceptions.RequestException as e:
        error_msg = f"Error connecting to MCP server: {str(e)}"
        logger.error(error_msg)
        raise Exception(error_msg)
    except Exception as e:
        error_msg = f"Error in facebook_audit: {str(e)}"
        logger.error(error_msg)
        raise Exception(error_msg)


def execute_scheduled_report(report_id):
    """
    Main function to execute a scheduled report.
    This is called by the scheduler.
    Handles last day snap for monthly reports.
    """
    try:
        report = ScheduledReport.objects.get(id=report_id, is_active=True)
    except ScheduledReport.DoesNotExist:
        logger.error(f"Scheduled report {report_id} not found or inactive")
        return
    
    # Handle last day snap for monthly reports
    if report.report_type == 'monthly':
        from datetime import datetime
        from calendar import monthrange
        
        day_list = report.get_day_list()
        if day_list and len(day_list) == 1:
            try:
                target_date = int(day_list[0])
                if target_date > 28:
                    # Check if today is the target date or the last day of the month
                    now = datetime.now()
                    _, last_day = monthrange(now.year, now.month)
                    
                    # If target date doesn't exist this month, use last day
                    if target_date > last_day:
                        if now.day != last_day:
                            logger.info(f"Monthly report {report_id}: Target date {target_date} doesn't exist this month. "
                                      f"Last day is {last_day}, today is {now.day}. Skipping.")
                            return
                        logger.info(f"Monthly report {report_id}: Running on last day ({last_day}) instead of target date {target_date}")
                    elif now.day != target_date:
                        # Target date exists but today is not that date
                        logger.info(f"Monthly report {report_id}: Today ({now.day}) is not the target date ({target_date}). Skipping.")
                        return
            except (ValueError, TypeError):
                pass  # Invalid date format, proceed anyway
    
    # Create execution log
    log = ReportExecutionLog.objects.create(
        scheduled_report=report,
        status='running'
    )
    
    start_time = time.time()
    
    try:
        # Execute the audit function (pass user, delivery method, and any user prompt)
        audit_result = execute_audit_function(report.report_name, report.user, report.delivery_method, report.user_prompt)
        
        if audit_result['success']:
            # Send the report via configured delivery method
            if report.delivery_method == 'email':
                send_report_email(report, audit_result['content'])
            elif report.delivery_method == 'slack':
                send_report_slack(report, audit_result['content'])
            
            # Update log
            log.status = 'success'
            log.execution_time_seconds = audit_result['execution_time']
            log.save()
        else:
            # Update log with error
            log.status = 'failed'
            log.error_message = audit_result.get('error', 'Unknown error')
            log.execution_time_seconds = audit_result['execution_time']
            log.save()
            logger.error(f"Report {report_id} execution failed: {audit_result.get('error')}")
    
    except Exception as e:
        execution_time = time.time() - start_time
        log.status = 'failed'
        log.error_message = str(e)
        log.execution_time_seconds = execution_time
        log.save()
        logger.error(f"Error executing report {report_id}: {str(e)}")

