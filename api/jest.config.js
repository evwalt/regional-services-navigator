module.exports = {
  testRegex: 'test/.*\\.spec\\.ts$',
  transform: { '^.+\\.ts$': ['ts-jest', { diagnostics: false, tsconfig: { rootDir: '.', module: 'commonjs', target: 'ES2023', emitDecoratorMetadata: true, experimentalDecorators: true, esModuleInterop: true } }] },
  moduleFileExtensions: ['ts', 'js', 'json'],
  testEnvironment: 'node',
};
