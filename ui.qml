import QtQuick 2.15
import QtQuick.Window 2.15

Window {
	visible: true
	width: 640
	height: 480
	title: "QML 测试"

	Rectangle {
		anchors.fill: parent
		color: "#101822"

		Text {
			anchors.centerIn: parent
			text: "Hello from QML"
			color: "white"
			font.pixelSize: 28
		}
	}
}
