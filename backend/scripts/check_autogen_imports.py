#!/usr/bin/env python3
"""
Quick script to check available AutoGen imports in version 0.7.2
"""

print("🔍 Checking AutoGen 0.7.2 imports...")

try:
    import autogen_agentchat
    print("✅ autogen_agentchat imported successfully")
    print(f"   Version: {getattr(autogen_agentchat, '__version__', 'unknown')}")
    print(f"   Available modules: {dir(autogen_agentchat)}")
except ImportError as e:
    print(f"❌ autogen_agentchat import failed: {e}")

try:
    import autogen_core
    print("✅ autogen_core imported successfully")
    print(f"   Version: {getattr(autogen_core, '__version__', 'unknown')}")
except ImportError as e:
    print(f"❌ autogen_core import failed: {e}")

# Try specific imports
print("\n🔍 Testing specific imports...")

try:
    from autogen_agentchat.agents import ConversableAgent
    print("✅ ConversableAgent imported from autogen_agentchat.agents")
except ImportError as e:
    print(f"❌ ConversableAgent import failed: {e}")

try:
    from autogen_agentchat.teams import GroupChat, GroupChatManager
    print("✅ GroupChat and GroupChatManager imported from autogen_agentchat.teams")
except ImportError as e:
    print(f"❌ GroupChat/GroupChatManager teams import failed: {e}")
    
    try:
        from autogen_agentchat.groupchat import GroupChat, GroupChatManager
        print("✅ GroupChat and GroupChatManager imported from autogen_agentchat.groupchat")
    except ImportError as e2:
        print(f"❌ GroupChat/GroupChatManager groupchat import failed: {e2}")

# Try alternative imports
print("\n🔍 Trying alternative import patterns...")

try:
    from autogen_agentchat import ConversableAgent
    print("✅ ConversableAgent imported directly from autogen_agentchat")
except ImportError as e:
    print(f"❌ Direct ConversableAgent import failed: {e}")

try:
    from autogen_agentchat import GroupChat
    print("✅ GroupChat imported directly from autogen_agentchat")
except ImportError as e:
    print(f"❌ Direct GroupChat import failed: {e}")

print("\n🎯 Recommended imports for AutoGen 0.7.2:")
print("   from autogen_agentchat.agents import ConversableAgent")
print("   from autogen_agentchat.teams import GroupChat, GroupChatManager")
