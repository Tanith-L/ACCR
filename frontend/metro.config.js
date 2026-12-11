// Mock and preview modes import files from these folders, so Metro must watch them.
const path = require('path');
const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);
config.watchFolders = [
  ...(config.watchFolders ?? []),
  path.resolve(__dirname, '../backend/fixtures'),
  path.resolve(__dirname, '../data/psa'),
];
// Files outside frontend/ must resolve packages from this app's node_modules,
// or the iOS and Android bundles fail.
config.resolver.nodeModulesPaths = [path.resolve(__dirname, 'node_modules')];

module.exports = config;
