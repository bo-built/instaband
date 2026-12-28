
# Instaband

*A collaborative platform for organizing community-driven musical performances.*

*See it live: [Instaband on Heroku]([https://example.com](https://instaband-f2c5d1b79d09.herokuapp.com/))

## About

Instaband is a Django application designed to facilitate the organization of collaborative live music events, bringing musicians together to perform in temporary band configurations.

Organizing these events involves coordinating musicians, managing setlists, collecting performance preferences, and distributing roles among participants. Instaband centralizes these workflows, reducing the administrative burden on organizers while encouraging equitable participation among musicians.

## Key Features

### Instaband Management

- Create and manage independent Instaband communities.
- Invite users to join an Instaband.
- Accept invitations and participate in multiple Instabands.
- Manage member and administrator permissions.

### Show Management

Administrators can:

- Create, schedule, and publish Instaband shows.
- Establish signup deadlines for show participation.
- Build setlists and define individual performance parts for each song.

### Member Participation

Members can:

- Browse upcoming shows and available song parts.
- Request one or more parts across a show's setlist.
- Identify their top three preferred parts to inform the assignment process.
- View finalized assignments.
- Volunteer for remaining unassigned parts.

### Automated Role Assignment

Instaband provides a preference-aware assignment system designed to promote equitable participation while accommodating individual musical interests.

Administrators can:

- Automatically generate suggested part assignments based on member requests.
- Distribute performance opportunities as evenly as possible among participating musicians.
- Prioritize members' top three preferred parts during assignment generation.
- Manually review and fine-tune suggested assignments.

The automated assignment process serves as a decision-support tool rather than a replacement for human judgment, allowing organizers to account for musical and interpersonal considerations that cannot be captured through assignment logic alone.

## Tech Stack

### Backend

- Python
- Django
- Django REST Framework

### Frontend

- Django Templates
- Alpine.js
- Bootstrap
- Bootswatch

## Project Goals

- Reduce the administrative overhead of organizing collaborative musical performances.
- Encourage equitable distribution of performance opportunities.
- Provide a transparent and accessible participation process.
- Balance automated decision-making with human oversight.
- Support community building and creative collaboration through music.

## Architecture & Engineering Principles

Instaband is designed with an emphasis on simplicity, maintainability, and clear separation of concerns.

- **Simple data models:** Maintain a straightforward relational data model with minimal inter-model dependencies and unnecessary abstraction.
- **Service-oriented business logic:** Encapsulate business rules and application workflows within discrete service functions, keeping logic decoupled from views and presentation layers.
- **Dedicated API layer:** Organize API endpoints separately from core business logic, providing clearly defined interfaces between the frontend and backend.
- **Consistent type hinting:** Use Python type annotations throughout service functions to establish explicit function contracts, improve readability, and support static analysis.
- **Maintainability over complexity:** Favor explicit, readable implementations over premature abstraction or unnecessary architectural complexity.
