import React from 'react';
import Editor from '@monaco-editor/react';
import EditorToolbar from './EditorToolbar';
import UserPresence from '../Collaboration/UserPresence';
import { EDITOR_OPTIONS } from '../../config/constants';

const CodeEditor = ({
  code,
  language,
  isRunning,
  users,
  cursors,
  onLanguageChange,
  onExecute,
  onCodeChange,
  onEditorMount
}) => {
  return (
    <div className="bg-gray-800 rounded-lg p-4">
      <EditorToolbar
        language={language}
        isRunning={isRunning}
        onLanguageChange={onLanguageChange}
        onExecute={onExecute}
      />
      
      <div className="h-96 border border-gray-700 rounded-lg overflow-hidden relative">
        <Editor
          height="100%"
          language={language}
          value={code}
          onChange={onCodeChange}
          onMount={onEditorMount}
          theme="vs-dark"
          options={EDITOR_OPTIONS}
        />
        
        <UserPresence users={users} cursors={cursors} />
      </div>
    </div>
  );
};

export default CodeEditor;