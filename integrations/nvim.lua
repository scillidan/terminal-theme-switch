-- Neovim integration for terminal-theme-switch.
--
-- Reads the generated appearance file on a timer; never parses stdout. Pass
-- opts.home in setup() so no PATH lookup is needed.
local M = {}

local is_windows = vim.fn.has("win32") == 1

local state_root
if is_windows then
	state_root = vim.env.LOCALAPPDATA or (vim.env.USERPROFILE .. "/AppData/Local")
else
	state_root = vim.env.XDG_STATE_HOME or (vim.env.HOME .. "/.local/state")
end
local appearance_file = state_root .. "/terminal-theme-switch/appearance"
local last_appearance
local schemes = {}
local runner

local function runner_from(home)
	if not home or home == "" then
		return nil
	end
	if is_windows then
		return ((home .. "/bin/terminal-theme-switch.cmd"):gsub("/", "\\"))
	end
	return home .. "/bin/terminal-theme-switch"
end

local function apply(appearance)
	local scheme = schemes[appearance]
	if not scheme then
		return
	end
	if vim.g.colors_name == scheme and vim.o.background == appearance then
		return
	end
	vim.o.background = appearance
	vim.cmd.colorscheme(scheme)
end

local function saved_appearance()
	local ok, lines = pcall(vim.fn.readfile, appearance_file)
	if not ok then
		return
	end
	local appearance = lines[1]
	if appearance == "dark" or appearance == "light" then
		return appearance
	end
end

local function command_args(...)
	if is_windows then
		return { "cmd.exe", "/c", runner or "terminal-theme-switch", ... }
	end
	return { runner or "terminal-theme-switch", ... }
end

local function run(command)
	local result = vim.system(command_args(command), { text = true }):wait()
	if result.code ~= 0 then
		vim.notify(
			"terminal-theme-switch: " .. vim.trim(result.stderr),
			vim.log.levels.ERROR
		)
		return
	end
	local appearance = saved_appearance()
	if appearance then
		last_appearance = appearance
		apply(appearance)
	end
end

function M.cycle()
	run("cycle")
end

function M.setup(opts)
	opts = opts or {}
	runner = opts.runner or runner_from(opts.home)
	schemes = { dark = opts.dark, light = opts.light }
	if not schemes.dark or not schemes.light then
		vim.notify(
			"terminal-theme-switch: setup({ dark = ..., light = ... }) required",
			vim.log.levels.ERROR
		)
		return
	end
	last_appearance = saved_appearance() or "dark"
	apply(last_appearance)

	local timer = vim.uv.new_timer()
	timer:start(
		1000,
		1000,
		vim.schedule_wrap(function()
			local appearance = saved_appearance()
			if appearance and appearance ~= last_appearance then
				last_appearance = appearance
				apply(appearance)
			end
		end)
	)
end

return M
