import requests
import re
import difflib
from datetime import datetime
import os
from dotenv import load_dotenv
import logging
from datetime import datetime


# Load environment variables
load_dotenv()

class Humanitix:
    def __init__(self, api_key=None):
        """Initialize Humanitix client with API key."""
        self.api_key = api_key or os.getenv("HUMANITIX_API_KEY")
    
    def validate_api_key(self):
        """Check if API key is available."""
        if not self.api_key:
            return False
        return True
    
    def get_all_events(self):
        """Fetch all events from Humanitix API using your API key."""
        url = "https://api.humanitix.com/v1/events?page=1"
        headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def get_event_attendees(self, event_id):
        """Fetch attendees for a specific event using the orders endpoint."""
        
        # Use the orders endpoint which we know works
        url = f"https://api.humanitix.com/v1/events/{event_id}/orders"
        
        headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        try:
            # Get page 1 to count orders
            params = {"page": 1}
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                orders_count = len(data.get("orders", []))
                return {"total_attendees": orders_count}
                
        except Exception as e:
            pass
        
        return None
    
    def find_event_by_name(self, user_input):
        """Find an event by name using fuzzy matching."""
        try:
            data = self.get_all_events()
            events = data.get("events", [])
            event_names = [e.get("name", "") for e in events]
            matches = difflib.get_close_matches(user_input, event_names, n=1, cutoff=0.5)
            if not matches:
                return None, None
            best_match = matches[0]
            event = next(e for e in events if e.get("name", "") == best_match)
            return best_match, event
        except Exception:
            return None, None
    
    def get_event_details(self, event):
        """Format a summary of a single event for Discord output."""
        name = event.get("name", "Unnamed Event")
        eid = event.get("_id", "No ID")
        desc = event.get("description", "No description provided.")
        # Remove HTML tags from description
        desc = re.sub(r'<[^>]+>', '', desc)
        start = event.get("startDate", "?")
        end = event.get("endDate", "?")
        # Format date/time if possible
        def format_dt(dt):
            try:
                return datetime.fromisoformat(dt.replace('Z', '+00:00')).strftime('%A, %d %B %Y, %I:%M %p')
            except Exception:
                return dt
        start_fmt = format_dt(start)
        end_fmt = format_dt(end)
        venue = event.get("eventLocation", {}).get("venueName", "?")
        bannerImage = event.get("bannerImage", "").get("url", "")
        url = event.get("url", None)

        event_fields = dict()
        event_fields["name"] = name
        event_fields["id"] = eid
        event_fields["venue"] = venue
        event_fields["start_fmt"] = start_fmt
        event_fields["end_fmt"] = end_fmt
        event_fields["description"] = desc.strip()
        event_fields["bannerImage"] = bannerImage
        event_fields["url"] = url
        event_fields["total_capacity"] = event.get("totalCapacity", None)

        return event_fields
    
    def list_events(self, year: int):
        """Get a formatted list of all events."""
        if not self.validate_api_key():
            return "❌ HUMANITIX_API_KEY not set in .env file."
        
        try:
            data = self.get_all_events()
            events = data.get("events", [])
            if not events:
                return "No events found."

            msg = "**Your Humanitix Events:**\n```\n"
            msg += f"{'Event':<60} {'Event Date':<12}\n"
            msg += "-" * 73 + "\n"

            for e in events:

                default_date = "1999-99-99"

                name = e.get("name", "Unnamed Event")
                start_date_str = e.get("startDate", default_date)

                start_date_match = re.search(r"\d{4}-\d{2}-\d{2}", start_date_str)

                if not start_date_match:
                    continue

                start_date_str = start_date_match.group()
                event_year = int(start_date_str[:4])

                if event_year != year:
                    continue

                msg += f"{name:<60} {start_date_match.group():<12}\n"

            msg += "```"
            return msg
        except Exception as e:
            return f"Error fetching events: {e}"
    
    def show_event_details_by_name(self, user_input):
        """Get event details by name."""
        if not self.validate_api_key():
            return "❌ HUMANITIX_API_KEY not set in .env file."
        
        try:
            best_match, event = self.find_event_by_name(user_input)
            if not event:
                return f"No event found matching '{user_input}'."
            return self.get_event_details(event)
        except Exception as e:
            return f"Error fetching event details: {e}"
    
    def get_ticket_status(self, user_input):
        """Get ticket status for an event by name."""
        if not self.validate_api_key():
            return "❌ HUMANITIX_API_KEY not set in .env file."
        
        try:
            best_match, event = self.find_event_by_name(user_input)
            if not event:
                return f"No event found matching '{user_input}'."
            
            # Get basic event info
            total_capacity = event.get("totalCapacity", None)
            
            # Try to get real-time attendee data
            event_id = event.get("_id")
            attendee_counts = self.get_event_attendees(event_id)
            
            if attendee_counts:
                # We got real attendee data!
                total_sold = attendee_counts.get("total_attendees", 0)
                
                if total_sold > total_capacity:
                    return (f"**{best_match}**\n"
                            f"Total capacity: {total_capacity}\n"
                            f"Attendees: {total_sold}\n"
                            f"Tickets remaining: {0}")
                
                tickets_remaining = total_capacity - total_sold if total_capacity else 0
                
                msg = f"**{best_match}**\n"
                msg += f"Total capacity: {total_capacity}\n"
                msg += f"Attendees: {total_sold}\n"
                msg += f"Tickets remaining: {tickets_remaining}"
            else:
                # Fallback to basic remaining tickets
                ticket_types = event.get("ticketTypes", [])
                tickets_remaining = sum(t.get("quantity", 0) for t in ticket_types if not t.get("disabled", False) and not t.get("deleted", False))
                
                msg = f"**{best_match}**\n"
                if total_capacity is not None:
                    msg += f"Total capacity: {total_capacity}\n"
                msg += f"Tickets remaining: {tickets_remaining}\n"
                msg += f"*(Real-time attendee data unavailable)*"
            
            return msg
        except Exception as e:
            return f"Error fetching ticket status: {e}"

    def update_ticket_capacity(self, user_input, new_capacity):
        """Update ticket capacity for an event by name."""
        if not self.validate_api_key():
            return "❌ HUMANITIX_API_KEY not set in .env file."
        
        try:
            # Validate new capacity
            try:
                new_capacity = int(new_capacity)
                if new_capacity < 0:
                    return "❌ Capacity cannot be negative."
            except ValueError:
                return "❌ Please provide a valid number for capacity."
            
            # Find the event
            best_match, event = self.find_event_by_name(user_input)
            if not event:
                return f"No event found matching '{user_input}'."
            
            event_id = event.get("_id")
            if not event_id:
                return "❌ Could not find event ID."
            
            # Get current attendee count to validate the change
            attendee_counts = self.get_event_attendees(event_id)
            current_attendees = attendee_counts.get("total_attendees", 0) if attendee_counts else 0
            
            if new_capacity < current_attendees:
                return f"❌ Cannot set capacity to {new_capacity} because there are already {current_attendees} attendees."
            
            # Update the event capacity via API
            url = f"https://api.humanitix.com/v1/events/{event_id}"
            headers = {
                "x-api-key": self.api_key,
                "Content-Type": "application/json"
            }
            
            # Prepare the update payload
            update_data = {
                "totalCapacity": new_capacity
            }
            
            response = requests.patch(url, headers=headers, json=update_data)
            
            if response.status_code == 200:
                tickets_remaining = new_capacity - current_attendees
                return (f"✅ **{best_match}** capacity updated successfully!\n"
                        f"**New capacity:** {new_capacity}\n"
                        f"**Current attendees:** {current_attendees}\n"
                        f"**Tickets remaining:** {tickets_remaining}")
            else:
                return f"❌ Failed to update capacity. API returned status {response.status_code}: {response.text}"
                
        except Exception as e:
            return f"Error updating ticket capacity: {e}"
