-- WezTerm integration for terminal-theme-switch.
--
-- Reads the generated state files and calls the one internal entry point. It
-- never parses stdout. Pass opts.home in setup() so no PATH lookup is needed.
local wezterm = require("wezterm")

local M = {}

local dark_scheme
local light_scheme
local runner

local is_windows = wezterm.target_triple == "x86_64-pc-windows-msvc"

local state_root
if is_windows then
	state_root = os.getenv("LOCALAPPDATA") or (os.getenv("USERPROFILE") .. "\\AppData\\Local")
else
	state_root = os.getenv("XDG_STATE_HOME") or (os.getenv("HOME") .. "/.local/state")
end
local state_dir = state_root .. "/terminal-theme-switch"

local function runner_from(home)
	if not home or home == "" then
		return nil
	end
	if is_windows then
		return ((home .. "/bin/terminal-theme-switch.cmd"):gsub("/", "\\"))
	end
	return home .. "/bin/terminal-theme-switch"
end

local function read_appearance()
	local file = io.open(state_dir .. "/appearance", "r")
	if not file then
		return nil
	end
	local value = file:read("l")
	file:close()
	if value == "dark" or value == "light" then
		return value
	end
	return nil
end

local function read_mode()
	local file = io.open(state_dir .. "/state.env", "r")
	if not file then
		return "system"
	end
	local mode
	for line in file:lines() do
		local value = line:match("^MODE=(.+)$")
		if value then
			mode = value
		end
	end
	file:close()
	if mode == "dark" or mode == "light" then
		return mode
	end
	return "system"
end

local function command_args(...)
	if is_windows then
		return { "cmd.exe", "/c", runner or "terminal-theme-switch", ... }
	end
	return { runner or "terminal-theme-switch", ... }
end

local function run(...)
	local called, ok, _, stderr = pcall(wezterm.run_child_process, command_args(...))
	if not called then
		wezterm.log_error("terminal-theme-switch: " .. tostring(ok))
		return false
	end
	if not ok then
		wezterm.log_error("terminal-theme-switch: " .. tostring(stderr))
		return false
	end
	return true
end

local function sync(window)
	local mode = read_mode()
	local applied = read_appearance()
	local appearance = mode
	if mode == "system" then
		appearance = window:get_appearance():find("Dark") and "dark" or "light"
	end
	local scheme = appearance == "light" and light_scheme or dark_scheme
	local overrides = window:get_config_overrides() or {}
	if overrides.color_scheme ~= scheme then
		overrides.color_scheme = scheme
		window:set_config_overrides(overrides)
	end
	-- WezTerm sees the OS appearance first-hand; in system mode pass it along
	-- once when the applied state differs, and let the core probe otherwise.
	if applied ~= appearance then
		if mode == "system" then
			run("apply", "--appearance", appearance, "--source", "wezterm")
		else
			run("apply")
		end
	end
end

local function cycle(window)
	run("cycle")
	sync(window)
end

function M.setup(config, schemes, opts)
	schemes = schemes or {}
	opts = opts or {}
	runner = opts.runner or runner_from(opts.home)
	dark_scheme, light_scheme = schemes.dark, schemes.light
	if not dark_scheme or not light_scheme then
		wezterm.log_error(
			"terminal-theme-switch: setup(config, { dark = ..., light = ... }) required"
		)
		return
	end
	config.color_scheme = dark_scheme
	config.keys = config.keys or {}
	table.insert(config.keys, {
		key = "C",
		mods = "LEADER|SHIFT",
		action = wezterm.action_callback(function(window)
			cycle(window)
		end),
	})
	wezterm.on("window-config-reloaded", function(window)
		sync(window)
	end)
	wezterm.on("update-status", function(window)
		sync(window)
	end)
end

return M
