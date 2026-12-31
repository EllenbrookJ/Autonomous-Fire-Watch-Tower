# System model (MBSE)

This is the SysML design behind FireTower: who uses it, what it does, and how the parts connect. It was built in Cameo Systems Modeler 2024x.

## Diagrams

**1. Use cases:** who uses the system and what for

![Use case diagram](1_use_case.png)

**2. Detect:** how a sensor reading becomes a fire event

![Detect activity diagram](2_detect_activity.png)

**3. Alert:** the order messages are sent in

![Alert sequence diagram](3_alert_sequence.png)

**4. Monitor:** sending alerts, waiting for replies and retrying

![Monitor activity diagram](4_monitor_activity.png)

**5. Evaluate trends:** how drone data is checked over time

![Evaluate trends activity diagram](5_evaluate_trends_activity.png)

**6. Support:** fixing hardware and software problems

![Support activity diagram](6_support_activity.png)

**7. System context:** the main parts and how they connect

![Internal block diagram](7_system_context_block.png)

The [master document](../docs/FireTower_Master_Document.pdf) explains each of these seven in detail.

**8. AI build (planned):** where AI will spot fires, make decisions and check with the drone

![AI build diagram](8_ai_build.png)

The first seven diagrams show the foundation version. This one shows what comes next, and [AI_BUILD.md](AI_BUILD.md) explains how it changes the design.

## Model file

`FireTower_SysML_Model.xml` is the model exported from Cameo as XMI. Other SysML tools may be able to import it, but how well that works depends on the tool. It covers the foundation version and does not include the AI build yet.

## Good to know

- The U.S. Forest Service appears only as an example customer, and ACME Mission Systems is made up. Neither took part.
- Please use the model for learning and other non-commercial purposes only. See [NOTICE](../NOTICE).
