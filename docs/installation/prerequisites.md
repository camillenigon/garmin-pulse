# Prerequisites

This guide explains how to prepare your Mac for Garmin Pulse.

You only need to complete these steps once.

If you already have all the required software installed, proceed
directly to the [Installation guide](guide.md).

## 1. System requirements

Garmin Pulse is currently developed and documented primarily
for macOS using Podman.

| Requirement | Purpose |
|---|---|
| macOS | Primary development operating system |
| Git | Download and update Garmin Pulse |
| uv | Manage Python and project dependencies |
| Python 3.14 | Run Garmin Pulse |
| Podman | Run PostgreSQL locally |
| Internet connection | Download dependencies and import Garmin data |

You do not need to install PostgreSQL separately.

Garmin Pulse provisions PostgreSQL 18 inside a local container.

A Garmin Personal API key is required for online imports,
but is not required to install the application.

Docker is available as an alternative configuration.
Docker compatibility requires independent validation.

## 2. Open Terminal

On your Mac:

1. Press Command + Space.
2. Type Terminal.
3. Press Enter.

Terminal is the application you will use to install and operate
Garmin Pulse.

Copy the commands in this guide into Terminal and press Enter
after each command.

Do not include the Markdown formatting around commands.

## 3. Install Homebrew

Homebrew is a package manager that simplifies installing
development tools on macOS.

Check whether Homebrew is already installed:

```bash
brew --version
```

If a version number appears, continue to the next section.

Otherwise, visit the official Homebrew website:

https://brew.sh/

Follow the installation instructions.

Complete any additional shell configuration instructions
displayed by the installer.

Close and reopen Terminal, then verify:

```bash
brew --version
```

## 4. Install Git

Git allows you to download Garmin Pulse and receive updates.

Check whether Git is available:

```bash
git --version
```

If Git is not installed, install it using Homebrew:

```bash
brew install git
```

Verify:

```bash
git --version
```

## 5. Install uv

Garmin Pulse uses uv to manage its Python environment
and locked dependencies.

Check whether uv is available:

```bash
uv --version
```

If necessary, install it:

```bash
brew install uv
```

Verify:

```bash
uv --version
```

Official documentation:

https://docs.astral.sh/uv/

## 6. Install Python 3.14

Garmin Pulse requires Python 3.14.

Use uv to install the required Python version:

```bash
uv python install 3.14
```

Verify:

```bash
uv python find 3.14
```

The command should return the location of a compatible
Python executable.

You do not need to:

- Replace the system Python installation.
- Create a virtual environment manually.
- Install Python packages globally.
- Install project dependencies using pip.

Garmin Pulse uses uv to manage its project environment.

## 7. Install Podman

Podman runs the PostgreSQL database used by Garmin Pulse.

On macOS, Podman uses a Linux virtual machine to run containers.

Follow the official macOS installation instructions:

https://podman.io/docs/installation

Use the official macOS installer.

After installation, open a new Terminal window.

Verify:

```bash
podman --version
```

## 8. Prepare the Podman machine

Check whether a Podman machine already exists:

```bash
podman machine list
```

### If no machine exists

Create the default machine:

```bash
podman machine init
```

Then start it:

```bash
podman machine start
```

The initial setup may take several minutes while Podman
downloads and prepares its virtual machine.

### If the default machine exists but is stopped

Start it:

```bash
podman machine start
```

### If a machine is already running

Do not initialize another machine.

Continue to the verification step.

### Verify Podman

```bash
podman machine list
podman info
```

The machine should be running and the information command
should complete without a connection error.

Do not remove existing Podman machines or volumes to
resolve installation problems.

They may contain persistent data from other applications.

## 9. Verify all prerequisites

Run the following commands:

```bash
git --version
uv --version
uv python find 3.14
podman --version
podman machine list
podman info
```

Expected results:

| Check | Expected result |
|---|---|
| Git | Version displayed |
| uv | Version displayed |
| Python | Python 3.14 executable located |
| Podman | Version displayed |
| Podman machine | Running |
| Podman information | No connection error |

If all checks succeed, your Mac is ready for Garmin Pulse.

## 10. What you do not need

Garmin Pulse manages several components automatically.

You do not need to manually:

- Install PostgreSQL.
- Create a PostgreSQL database.
- Create database users.
- Generate database passwords.
- Create database tables.
- Apply individual SQL files.
- Create a Python virtual environment.
- Copy .env.example to .env.
- Configure Garmin credentials before installation.

The Garmin Pulse installation process prepares the application
environment and database.

## 11. Privacy and security

Garmin Pulse is designed to run locally.

Your installation may contain sensitive personal information,
including health measurements and activity history.

Keep the following private:

- Garmin Personal API credentials.
- Database credentials.
- Database backups.
- Personal Garmin exports.
- Private local configuration files.

Never commit these files to Git or publish them in a support
request.

Use one Garmin account per database.

## 12. Troubleshooting

### Command not found

Verify that the relevant software is installed.

Close and reopen Terminal after installing new tools.

Check that any required shell configuration steps were completed.

### Python 3.14 unavailable

```bash
uv python install 3.14
uv python find 3.14
```

### Podman connection unavailable

```bash
podman machine list
```

If the default machine is stopped:

```bash
podman machine start
```

Then verify:

```bash
podman info
```

For additional help, see the
[Troubleshooting guide](troubleshooting.md).

## 13. Next steps

Your Mac is now ready for Garmin Pulse.

Continue with:

1. [Installation guide](guide.md)
2. [Your first Garmin Pulse session](first-run.md)
3. [Everyday usage](../usage/daily-usage.md)

## Official resources

- [Homebrew](https://brew.sh/)
- [Git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/)
- [Python](https://www.python.org/)
- [Podman](https://podman.io/)
- [PostgreSQL](https://www.postgresql.org/)
