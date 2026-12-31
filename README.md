# ShuffleBand

*A collaborative platform for organizing community-driven musical performances.*

[See it Live](https://shuffle.band/)

## About

ShuffleBand is a Django application designed to facilitate the organization of collaborative live music events, bringing musicians together to perform in temporary band configurations.

Organizing these events involves coordinating musicians, building setlists, defining performance parts, collecting performance preferences, and distributing roles among participants. ShuffleBand centralizes these workflows, reducing the administrative burden on organizers while encouraging equitable participation among musicians.

## Key Features

### ShuffleBand Management

- Create and manage independent ShuffleBand communities.
- Invite users to join a ShuffleBand.
- Accept invitations and participate in multiple ShuffleBands.
- Manage member and administrator permissions.

### Show Management

Administrators can:

- Create, schedule, and publish ShuffleBand shows.
- Establish signup deadlines for show participation.
- Build setlists and define individual performance parts for each song.

### AI-Assisted Setlist Development

ShuffleBand integrates generative AI to assist organizers in exploring show concepts, discovering relevant songs, and defining performance requirements.

Administrators can:

- Generate song suggestions based on a show theme, genre, or custom prompt.
- Iteratively explore additional suggestions without duplicating existing setlist entries or previously suggested songs.
- Discover a diverse selection of artists, with artist duplication prevented within individual suggestion batches.
- Add suggested songs directly to a show's setlist.
- Automatically generate suggested vocal and instrumental parts for individual songs.
- Review and customize generated parts to suit the intended live arrangement.

When instrumentation suggestions cannot be generated, the application falls back to a predefined set of default performance parts, preserving the existing song creation workflow.

AI-assisted features are optional and serve as creative and administrative aids rather than replacements for an organizer's musical judgment.

### Member Participation

Members can:

- Browse upcoming shows and available song parts.
- Request one or more parts across a show's setlist.
- Identify their top three preferred parts to inform the assignment process.
- View published assignments.
- Volunteer for remaining unassigned parts.

### Automated Role Assignment

ShuffleBand provides a preference-aware assignment system designed to promote equitable participation while accommodating individual musical interests.

Administrators can:

- Automatically generate suggested part assignments based on member requests.
- Distribute performance opportunities as evenly as possible among participating musicians.
- Prioritize members' top three preferred parts during assignment generation.
- Lock individual assignments to preserve them during subsequent assignment generation.
- Manually review and fine-tune suggested assignments.
- Publish initial assignments and open volunteering for remaining parts.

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
- Sass
- Custom Bootstrap theme

## Project Goals

- Reduce the administrative overhead of organizing collaborative musical performances.
- Lower barriers to organizing and participating in live music experiences.
- Facilitate creative exploration through AI-assisted setlist development.
- Encourage equitable distribution of performance opportunities.
- Provide a transparent and accessible participation process.
- Balance automated decision-making with human oversight.
- Support community building and creative collaboration through music.

## Architecture & Engineering Principles

ShuffleBand is designed with an emphasis on simplicity, maintainability, and clear separation of concerns.

- **Simple data models:** Maintain a straightforward relational data model with minimal inter-model dependencies and unnecessary abstraction.
- **Service-oriented business logic:** Encapsulate business rules and application workflows within discrete service functions, keeping logic decoupled from views and presentation layers.
- **Dedicated API layer:** Organize API endpoints separately from core business logic, providing clearly defined interfaces between the frontend and backend.
- **Consistent type hinting:** Use Python type annotations throughout service functions to establish explicit function contracts, improve readability, and support static analysis.
- **Purpose-driven automation:** Apply generative AI to open-ended creative exploration and deterministic optimization algorithms to constrained role assignment problems, selecting technologies appropriate to each use case.
- **Graceful degradation:** Preserve core application functionality when AI-assisted features are unavailable or unable to produce usable results.
- **Human-in-the-loop design:** Provide review and modification capabilities for generated suggestions and automated assignments, maintaining organizer control throughout the show development process.
- **Maintainability over complexity:** Favor explicit, readable implementations over premature abstraction or unnecessary architectural complexity.
