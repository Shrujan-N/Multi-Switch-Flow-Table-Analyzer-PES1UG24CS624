# flow_analyzer.py

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet
from ryu.lib.packet import ethernet
from ryu.lib.packet import ether_types
from ryu.lib import hub # Used for creating our monitoring thread

class FlowAnalyzer(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(FlowAnalyzer, self).__init__(*args, **kwargs)
        # This dictionary stores the MAC address of a host and which switch port it's on.
        # Format: {dpid: {mac_addr: port}}
        self.mac_to_port = {}
        # This will hold the datapath (switch) objects for easy access.
        self.datapaths = {}
        # This command starts our analyzer thread in the background.
        self.monitor_thread = hub.spawn(self._monitor)

    # This function runs when a switch first connects to the controller.
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Store the datapath object.
        self.datapaths[datapath.id] = datapath
        self.mac_to_port.setdefault(datapath.id, {})

        # Install the crucial "table-miss" flow entry.
        # This rule says: "If a packet arrives and doesn't match any other rule,
        # send it to the controller". This is how our controller learns.
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)
        self.logger.info("Switch %s connected and table-miss rule installed.", datapath.id)

    # A helper function to make adding flow rules easier.
    def add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                match=match, instructions=inst)
        datapath.send_msg(mod)

    # This is the main logic for our learning switch.
    # It runs whenever a packet is sent to the controller.
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]

        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return # Ignore LLDP packets
        
        dst = eth.dst
        src = eth.src
        dpid = datapath.id

        # 1. Learn the source MAC address to avoid flooding next time.
        self.mac_to_port[dpid][src] = in_port

        # 2. Decide the output port.
        if dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][dst]
        else:
            out_port = ofproto.OFPP_FLOOD # Flood if destination is unknown

        actions = [parser.OFPActionOutput(out_port)]

        # 3. Install a flow rule to handle this traffic in the switch directly.
        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst, eth_src=src)
            self.add_flow(datapath, 1, match, actions)

        # 4. Send the packet out.
        data = None
        if msg.buffer_id == ofproto.OFP_NO_BUFFER:
            data = msg.data
        out = parser.OFPPacketOut(datapath=datapath, buffer_id=msg.buffer_id,
                                  in_port=in_port, actions=actions, data=data)
        datapath.send_msg(out)

    # This function runs in a separate thread, polling the switches every 10 seconds.
    def _monitor(self):
        while True:
            for dp in self.datapaths.values():
                self._request_stats(dp)
            hub.sleep(10)

    # This function sends a request to a switch asking for its flow table stats.
    def _request_stats(self, datapath):
        self.logger.debug('Sending stats request to switch %s', datapath.id)
        parser = datapath.ofproto_parser
        req = parser.OFPFlowStatsRequest(datapath)
        datapath.send_msg(req)

    # This function runs when a switch sends back its flow table stats.
    @set_ev_cls(ofp_event.EventOFPFlowStatsReply, MAIN_DISPATCHER)
    def _flow_stats_reply_handler(self, ev):
        body = ev.msg.body
        dpid = ev.msg.datapath.id

        self.logger.info('----------------------------------------')
        self.logger.info('Flow Table for Switch: %s', dpid)
        self.logger.info('----------------------------------------')
        self.logger.info('cookie  priority  packet_count  byte_count  match')
        self.logger.info('------  --------  ------------  ----------  -----------------')

        for stat in sorted([flow for flow in body if flow.priority == 1], key=lambda flow: (flow.match['in_port'])):
            # Identify active vs. unused rules. A rule is "active" if it has matched at least one packet.
            active_status = "ACTIVE" if stat.packet_count > 0 else "UNUSED"
            
            self.logger.info('%06x  %8d  %12d  %10d  %s',
                             stat.cookie, stat.priority,
                             stat.packet_count, stat.byte_count, stat.match)
            self.logger.info('  -> Status: %s', active_status)
        self.logger.info('----------------------------------------\n')
