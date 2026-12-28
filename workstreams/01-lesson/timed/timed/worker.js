chrome.action.onClicked.addListener(t=>chrome.tabs.create({url:'panel.html#'+t.id}))
