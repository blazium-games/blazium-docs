:allow_comments: False

.. _doc_blazium_ai_agents:

AI agents and MCP
=================

An assistant on your computer can inspect the open Blazium Engine project.
The editor's JustAMCP module exposes tools for scenes, scripts and resources
over the Model Context Protocol (MCP). Start with a read-only request to verify
which project the assistant can see.

Choose a connection
-------------------

* **Editor MCP** connects a local client to the running editor. The default
  address is ``http://127.0.0.1:6506/mcp``. Keep it on your computer.
* **Skills** give the agent instructions for working with the engine.
  Installing a skill does not grant access to a project.
* **Agent Client Protocol (ACP)** lets a compatible editor start and
  communicate with an agent. An ACP preset does not authorize MCP access.

For publishing and player accounts, use the separate
`Blazium Games connectors <https://docs.blazium.games/docs/connectors>`__.
The developer server manages store pages and builds. The player server
manages a library and purchases. Both use account permissions and OAuth.

Connect a local client
----------------------

1. Open the project in Blazium Engine. In **Editor Settings**, search for
   **JustAMCP** and enable the server. If the project overrides editor settings,
   check **Project Settings** as well.
2. Install `blazium-cli <https://blazium.app/download/cli>`__ version
   0.1.34 or later. The client must be able to run it from its PATH.
3. Set ``BLAZIUM_MCP_TOKEN`` in your client's private environment using
   the token from the editor. Restart the client after changing its environment.
4. Run the following command in the project folder to check your client ID
   and the supported settings paths.

   .. code-block:: text

      blazium-cli skill list --json

5. This example registers Codex for the current project. The first command
   installs the optional skills. The second configures the local connection.

   .. code-block:: text

      blazium-cli skill install --agent codex --scope project
      blazium-cli skill mcp-setup --agent codex --scope project

   To use another client, select its profile on the
   `editor connectors page <https://blazium.app/connectors>`__. Cline CLI,
   Goose, Hermes and OpenClaw use global settings. Review the effect on
   other projects before applying a global configuration.

6. Reload your client, review the requested access and ask it to describe the
   current scene without editing anything. Check the scene name and node tree
   against the editor before allowing changes.

.. warning::

   Keep editor tokens out of chat, repositories and shared configuration files.
   Never send an editor token to a hosted MCP server. Review your provider's
   privacy settings before allowing it to process project files.

The default CLI connection starts a local process over standard input and
output. If you prefer direct Streamable HTTP, use the editor address and
configure the bearer token through the client's private authentication settings.
Register only one connection to the editor in each client.

Check or remove a connection
-----------------------------

If a request times out, confirm the project is open, the server is enabled
and the configured port matches the editor. If authorization fails, check
that the client can read the current token. Refresh the tool list after
changing settings. A remote cloud session cannot reach your local editor.

To disconnect the project used in the example, run these commands from the
same folder. Use the original client ID and scope if you changed them.

.. code-block:: text

   blazium-cli skill mcp-remove --agent codex --scope project
   blazium-cli skill remove --agent codex --scope project

Remove the token from your client's environment. Disable JustAMCP in the
editor when no other clients need it.
